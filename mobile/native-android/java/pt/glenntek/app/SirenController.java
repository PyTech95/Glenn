package pt.glenntek.app;

import android.content.Context;
import android.content.Intent;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;

/**
 * Starts and stops the siren, wherever the request comes from:
 *
 *   REMOTE    the owner pressed "sound siren" on another phone, or the server says the siren must be on
 *   INTRUDER  the phone decided by itself: too many wrong PINs, or the SIM card was taken out
 *   ALARM     the movement alarm armed in the app went off (it stops only with the alarm's own PIN, in the app)
 *   TEST      "hear the siren for 3 seconds" in the app
 *
 * The sound runs in SirenService, so it keeps going with the app closed and the screen locked.
 */
public final class SirenController {
    public static final String REMOTE = "remote";
    public static final String INTRUDER = "intruder";
    public static final String ALARM = "alarm";
    public static final String TEST = "test";

    private static final String TAG = "Glenntek";
    static final long MAX_MS = 30 * 60 * 1000L;      // a siren nobody stops ends by itself after half an hour
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private static volatile boolean active = false;
    private static volatile boolean stoppable = true;
    private static volatile String reason = "";
    private static volatile boolean confirmed = false;      // the server has said "the siren is on" since it started
    private static Runnable limit;

    private SirenController() {}

    public static boolean isActive() { return active; }

    /** Whether the person holding the phone may stop it (after proving they know the phone's unlock code). */
    public static boolean stoppable() { return stoppable; }

    /** A siren that is part of an alert (not the movement alarm, not a test): the server is told when it starts and stops. */
    public static boolean partOfAlert() { return REMOTE.equals(reason) || INTRUDER.equals(reason); }

    /**
     * Such a siren also ends when the server says "off" - but only once the server has said "on" for it.
     * A siren the phone started by itself (wrong PINs with no connection) must not be silenced by an answer
     * from a server that has not yet heard about it.
     */
    public static boolean stopsWithServer() { return partOfAlert() && confirmed; }

    static void confirmedByServer() { confirmed = true; }

    private static Context app(Context ctx) { return ctx.getApplicationContext() != null ? ctx.getApplicationContext() : ctx; }

    /**
     * @param screen   show the "lost phone" screen with the owner's message over the lock screen
     * @param canStop  whether it can be stopped on the phone itself
     * @param seconds  stop by itself after this many seconds (0: after half an hour)
     */
    public static synchronized void start(Context context, String why, boolean screen, boolean canStop, int seconds) {
        final Context ctx = app(context);
        active = true;
        stoppable = canStop;
        reason = why == null ? REMOTE : why;
        confirmed = REMOTE.equals(reason);
        Intent service = new Intent(ctx, SirenService.class);
        service.putExtra("reason", reason);
        service.putExtra("screen", screen);
        service.putExtra("stoppable", canStop);
        service.putExtra("seconds", seconds);
        try {
            ContextCompat.startForegroundService(ctx, service);
        } catch (Exception e) {
            // Android did not let a service start from the background (see "Display over other apps" in the app's
            // setup list). The siren then sounds from here, for as long as Android keeps the app's process.
            Log.w(TAG, "siren service refused, sounding without it: " + e);
            SirenPlayer.start(ctx);
            if (limit != null) MAIN.removeCallbacks(limit);
            limit = new Runnable() {
                @Override public void run() { stop(ctx, true); }
            };
            MAIN.postDelayed(limit, seconds > 0 ? seconds * 1000L : MAX_MS);
        }
    }

    /** SirenService tells the controller what is sounding when Android restarted the app in the middle of a siren. */
    static synchronized void resumed(String why, boolean canStop) {
        active = true;
        stoppable = canStop;
        reason = why == null ? REMOTE : why;
    }

    /**
     * @param tellServer true when it was stopped on the phone itself: the server must then stop asking for it,
     *                   otherwise the phone's next report would start it again
     */
    public static synchronized void stop(Context context, boolean tellServer) {
        final Context ctx = app(context);
        boolean was = active;
        boolean reported = partOfAlert();
        active = false;
        if (limit != null) {
            MAIN.removeCallbacks(limit);
            limit = null;
        }
        SirenPlayer.stop();
        try {
            ctx.stopService(new Intent(ctx, SirenService.class));
        } catch (Exception ignored) {
            // it was not running
        }
        SirenActivity.close();
        if (!was) return;
        GlenntekNativePlugin.emit("sirenStopped", new JSObject());
        if (tellServer && reported && NativeStore.configured(ctx)) {
            NativeStore.prefs(ctx).edit().putBoolean("siren_stop_pending", true).apply();
            new Thread(new Runnable() {
                @Override public void run() { Api.ping(ctx, Locator.recent(ctx, 600000)); }
            }).start();
        }
    }
}
