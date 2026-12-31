package pt.glenntek.app;

import android.app.Notification;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;

import androidx.core.app.NotificationCompat;
import androidx.core.content.ContextCompat;

/**
 * Keeps the siren sounding with the app closed and the screen locked. Started and stopped by SirenController only.
 *
 * While it runs it also listens for the phone being unlocked: whoever gets past the lock screen is the owner,
 * so a siren that may be stopped on the phone stops at that moment.
 */
public class SirenService extends Service {
    private static final int NOTIFICATION = 51002;

    private final Handler main = new Handler(Looper.getMainLooper());
    private BroadcastReceiver unlockWatch;
    private Runnable limit;
    private boolean entered;
    private int kind = -1;

    @Override public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        boolean screen = intent == null || intent.getBooleanExtra("screen", true);
        boolean stoppable = intent == null || intent.getBooleanExtra("stoppable", true);
        int seconds = intent != null ? intent.getIntExtra("seconds", 0) : 0;
        String reason = intent != null ? intent.getStringExtra("reason") : null;
        SirenController.resumed(reason, stoppable);

        if (!entered) {                 // once per run: asking again makes Android judge the moment again
            entered = true;
            Channels.ensure(this);
            kind = Foreground.enter(this, NOTIFICATION, notification(screen, stoppable), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        }
        ShutdownWatch.ensure(this);
        // In the rare moment when Android only allows a short service (the first seconds after the phone starts),
        // the siren sounds for a couple of minutes; the server still asks for it, so the next check-in starts it again.
        final boolean brief = kind < 0 || Foreground.isShort(kind);

        if (!SirenPlayer.playing()) SirenPlayer.start(this);

        if (stoppable && unlockWatch == null) {
            unlockWatch = new BroadcastReceiver() {
                @Override public void onReceive(Context context, Intent received) {
                    SirenController.stop(getApplicationContext(), true);
                }
            };
            try {
                ContextCompat.registerReceiver(this, unlockWatch, new IntentFilter(Intent.ACTION_USER_PRESENT), ContextCompat.RECEIVER_NOT_EXPORTED);
            } catch (Exception e) {
                unlockWatch = null;
            }
        }

        if (limit != null) main.removeCallbacks(limit);
        limit = new Runnable() {
            @Override public void run() { SirenController.stop(getApplicationContext(), !brief); }
        };
        long lasts = seconds > 0 ? seconds * 1000L : SirenController.MAX_MS;
        main.postDelayed(limit, brief ? Math.min(lasts, Foreground.SHORT_MS) : lasts);

        if (screen) SirenActivity.open(this, false);
        return START_REDELIVER_INTENT;
    }

    private Notification notification(boolean screen, boolean stoppable) {
        SharedPreferences sp = NativeStore.prefs(this);
        String message = sp.getString("lost_message", "");
        String title = screen ? NativeStore.text(this, "Telemóvel perdido", "Lost phone") : "Glenntek";
        String body = !screen ? NativeStore.text(this, "Sirene a tocar", "Siren sounding")
                : !message.isEmpty() ? message
                : NativeStore.text(this, "Este telemóvel foi dado como perdido pelo dono.", "This phone was reported lost by its owner.");
        int pending = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE;

        NotificationCompat.Builder builder = new NotificationCompat.Builder(this, Channels.SIREN)
                .setSmallIcon(R.drawable.ic_stat_glenntek)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
                .setPriority(NotificationCompat.PRIORITY_MAX)
                .setCategory(NotificationCompat.CATEGORY_ALARM)
                .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                .setOngoing(true)
                .setAutoCancel(false);
        if (screen) {
            Intent open = new Intent(this, SirenActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            PendingIntent show = PendingIntent.getActivity(this, 1, open, pending);
            builder.setContentIntent(show).setFullScreenIntent(show, true);
            if (stoppable) {
                Intent ask = new Intent(this, SirenActivity.class).putExtra("ask", true)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                builder.addAction(0, NativeStore.text(this, "Parar sirene", "Stop siren"), PendingIntent.getActivity(this, 2, ask, pending));
            }
        } else {
            Intent app = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            builder.setContentIntent(PendingIntent.getActivity(this, 3, app, pending));
        }
        return builder.build();
    }

    @Override
    public void onDestroy() {
        if (limit != null) main.removeCallbacks(limit);
        if (unlockWatch != null) {
            try {
                unregisterReceiver(unlockWatch);
            } catch (Exception ignored) {
                // it was never registered
            }
            unlockWatch = null;
        }
        SirenPlayer.stop();
        super.onDestroy();
    }
}
