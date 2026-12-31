package pt.glenntek.app;

import android.annotation.SuppressLint;
import android.app.Notification;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.util.Log;

import androidx.core.app.NotificationCompat;
import androidx.core.content.ContextCompat;

/**
 * The close watch while the phone is on alert (wrong PINs, SIM removed, movement alarm, or marked as lost
 * by its owner). For half an hour it
 *   - reports where the phone is every 30 seconds, so the owner sees it move on the map;
 *   - takes a photograph with both cameras every 5 minutes, when Android lets it (see below).
 * After that the quarter-hourly check-in (HeartbeatWorker) carries on, so the battery of a lost phone lasts.
 * It stops at once when the owner marks the phone as safe.
 *
 * What Android lets it do depends on the moment it was started:
 *   - started by TheftAdminReceiver while Android reports a wrong unlock code: camera and location, for as long
 *     as it runs, whatever the owner chose for the location permission. This is why it is started right there.
 *   - started at any other moment with the app closed (the owner marked the phone as lost, the SIM was taken out):
 *     the location only, and only with the permission "Allow all the time". No camera: Android does not open
 *     the camera for an app that is not on screen.
 */
public class TheftTrackService extends Service {
    private static final String TAG = "Glenntek";
    private static final int NOTIFICATION = 51003;
    private static final long REPORT_EVERY_MS = 30000;
    private static final long PHOTO_EVERY_MS = 5 * 60000;
    private static final long MAX_RUN_MS = 30 * 60000;

    private static volatile boolean running = false;

    private HandlerThread thread;
    private Handler handler;
    private long startedAt;
    private long lastPhoto;
    private volatile Location newest;
    private LocationListener listener;
    private boolean entered;
    private int kind = -1;

    public static boolean isRunning() { return running; }

    public static void start(Context context) {
        if (running) return;
        Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        if (!NativeStore.protecting(ctx)) return;
        try {
            ContextCompat.startForegroundService(ctx, new Intent(ctx, TheftTrackService.class));
        } catch (Exception e) {
            Log.w(TAG, "close watch could not start from the background: " + e);
        }
    }

    /**
     * Starts the watch anew, for the moment at which Android allows the camera and the location (a wrong unlock
     * code is being reported). A watch that was started earlier at a lesser moment is replaced, so that this one
     * gets both; and a new burst of wrong codes gets a new half hour.
     */
    public static void startFresh(Context context) {
        Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        if (!NativeStore.protecting(ctx)) return;
        try {
            if (running) ctx.stopService(new Intent(ctx, TheftTrackService.class));
        } catch (Exception ignored) {
            // it was not running
        }
        try {
            ContextCompat.startForegroundService(ctx, new Intent(ctx, TheftTrackService.class));
        } catch (Exception e) {
            Log.w(TAG, "close watch could not start: " + e);
        }
    }

    public static void stop(Context context) {
        if (!running) return;
        Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        try {
            ctx.stopService(new Intent(ctx, TheftTrackService.class));
        } catch (Exception ignored) {
            // it was not running
        }
    }

    @Override public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        goForeground();
        if (running) return START_STICKY;
        ShutdownWatch.ensure(this);
        if (kind < 0 || Foreground.isShort(kind)) {
            // Android allows no long work at this moment (it happens in the first seconds after the phone starts).
            // One report now; the check-in every quarter of an hour carries on, and starts the watch again.
            new Thread(new Runnable() {
                @Override public void run() {
                    try {
                        Api.ping(TheftTrackService.this, Locator.recent(TheftTrackService.this, 600000));
                    } catch (Exception e) {
                        Log.w(TAG, "report failed: " + e);
                    }
                    stopSelf();
                }
            }).start();
            return START_NOT_STICKY;
        }
        running = true;
        startedAt = System.currentTimeMillis();
        // The capture that raised the alert has just taken a photograph: the first one from here comes a minute later.
        lastPhoto = startedAt - PHOTO_EVERY_MS + 60000;
        thread = new HandlerThread("glenntek-watch");
        thread.start();
        handler = new Handler(thread.getLooper());
        listen();
        handler.post(tick);
        return START_STICKY;
    }

    private final Runnable tick = new Runnable() {
        @Override public void run() {
            try {
                long now = System.currentTimeMillis();
                if (now - startedAt >= MAX_RUN_MS) {
                    NativeStore.prefs(TheftTrackService.this).edit().putBoolean("trail_done", true).apply();
                    stopSelf();
                    return;
                }
                Location where = newest;
                if (where == null || now - where.getTime() > 120000) where = Locator.recent(TheftTrackService.this, 120000);
                Api.ping(TheftTrackService.this, where);          // the answer may end the alert: DeviceState then stops this service
                if (running && now - lastPhoto >= PHOTO_EVERY_MS && Foreground.camera(kind)) {
                    lastPhoto = now;
                    IntruderCaptureService.start(TheftTrackService.this, 0, "trail");
                }
            } catch (Exception e) {
                Log.w(TAG, "close watch step failed: " + e);
            }
            if (running && handler != null) handler.postDelayed(this, REPORT_EVERY_MS);
        }
    };

    /** Keeps asking the phone where it is, so each report carries a position that is seconds old. */
    @SuppressLint("MissingPermission")
    private void listen() {
        if (!Locator.allowed(this)) return;
        try {
            LocationManager lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
            if (lm == null) return;
            listener = new LocationListener() {
                @Override public void onLocationChanged(Location l) {
                    if (l == null) return;
                    Location have = newest;
                    // Prefer a newer position, unless it is much less exact than one taken moments ago.
                    if (have == null || l.getTime() - have.getTime() > 20000 || !l.hasAccuracy() || !have.hasAccuracy() || l.getAccuracy() <= have.getAccuracy() * 1.5f) newest = l;
                }
                @Override public void onStatusChanged(String provider, int status, Bundle extras) {}
                @Override public void onProviderEnabled(String provider) {}
                @Override public void onProviderDisabled(String provider) {}
            };
            for (String provider : Locator.providers(lm)) {
                try {
                    lm.requestLocationUpdates(provider, 15000L, 0f, listener, thread.getLooper());
                } catch (Exception ignored) {
                    // this provider cannot be used from the background on this phone
                }
            }
        } catch (Exception e) {
            Log.w(TAG, "location updates refused: " + e);
        }
    }

    private void goForeground() {
        if (entered) return;            // once per run: asking again makes Android judge the moment again
        entered = true;
        Channels.ensure(this);
        Notification notification = new NotificationCompat.Builder(this, Channels.PROTECTION)
                .setSmallIcon(R.drawable.ic_stat_glenntek)
                .setContentTitle("Glenntek")
                .setContentText(NativeStore.text(this, "Proteção ativa", "Protection active"))
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .setVisibility(NotificationCompat.VISIBILITY_SECRET)
                .setOngoing(true)
                .build();
        int camera = Phone.camera(this) ? ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA : 0;
        int location = Locator.allowed(this) ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0;
        // Holding "camera" here is what lets the photographs every five minutes be taken: Android opens the camera
        // for the app as long as a service that was allowed the camera when it started is still running.
        kind = Foreground.enter(this, NOTIFICATION, notification, camera | location, location, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
    }

    @Override
    public void onDestroy() {
        running = false;
        try {
            if (listener != null) {
                LocationManager lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
                if (lm != null) lm.removeUpdates(listener);
            }
        } catch (Exception ignored) {
            // nothing was registered
        }
        try {
            if (handler != null) handler.removeCallbacks(tick);
            if (thread != null) thread.quitSafely();
        } catch (Exception ignored) {
            // already stopped
        }
        super.onDestroy();
    }
}
