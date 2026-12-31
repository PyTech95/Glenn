package pt.glenntek.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;

/** The app's three kinds of notification, as Android lists them in the phone's settings. */
public final class Channels {
    /** Orders, repairs and theft alerts. The name must match ALERT_CHANNEL in backend/app_push.py. */
    public static final String ALERTS = "glenntek_alerts";
    /** The quiet line shown while the phone takes a photo or reports where it is. Hidden on the lock screen. */
    public static final String PROTECTION = "glenntek_protection";
    /** The lost-phone screen with the siren. The sound itself is played by SirenPlayer, not by the notification. */
    public static final String SIREN = "glenntek_siren";

    private Channels() {}

    public static void ensure(Context ctx) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            NotificationChannel alerts = new NotificationChannel(ALERTS,
                    NativeStore.text(ctx, "Avisos da Glenntek", "Glenntek notices"), NotificationManager.IMPORTANCE_HIGH);
            alerts.setDescription(NativeStore.text(ctx, "Encomendas, reparações e alertas de proteção", "Orders, repairs and protection alerts"));
            nm.createNotificationChannel(alerts);

            NotificationChannel quiet = new NotificationChannel(PROTECTION,
                    NativeStore.text(ctx, "Proteção em funcionamento", "Protection at work"), NotificationManager.IMPORTANCE_LOW);
            quiet.setDescription(NativeStore.text(ctx, "Aparece enquanto a proteção regista uma tentativa ou a localização", "Shown while protection records an attempt or the location"));
            quiet.setLockscreenVisibility(Notification.VISIBILITY_SECRET);
            quiet.setSound(null, null);
            quiet.setShowBadge(false);
            nm.createNotificationChannel(quiet);

            NotificationChannel siren = new NotificationChannel(SIREN,
                    NativeStore.text(ctx, "Sirene de telemóvel perdido", "Lost-phone siren"), NotificationManager.IMPORTANCE_HIGH);
            siren.setDescription(NativeStore.text(ctx, "O ecrã de telemóvel perdido, com a sirene", "The lost-phone screen, with the siren"));
            siren.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            siren.setSound(null, null);
            siren.enableVibration(false);
            nm.createNotificationChannel(siren);
        } catch (Exception ignored) {
            // without channels Android falls back to its default one
        }
    }
}
