package pt.glenntek.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.util.Log;

/**
 * Two announcements from Android:
 *   - the SIM card changed   -> SimWatch checks whether it was taken out;
 *   - the phone is shutting down -> the server is told "power_off" in the second or two that are left.
 *     When that does not get through, BootReceiver reports "device_booted" the next time the phone starts.
 */
public class SimStateReceiver extends BroadcastReceiver {
    private static final String TAG = "Glenntek";

    @Override
    public void onReceive(final Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) return;
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        final String action = intent.getAction();
        final boolean shutdown = Intent.ACTION_SHUTDOWN.equals(action) || "android.intent.action.QUICKBOOT_POWEROFF".equals(action);
        if (!NativeStore.enabled(ctx)) {
            if (!shutdown) SimWatch.remember(ctx);
            return;
        }
        final PendingResult pending = goAsync();        // keeps the app alive for the few seconds the report needs
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    if (shutdown) Api.eventOrKeep(ctx, "power_off", 4000);
                    else SimWatch.check(ctx);
                } catch (Exception e) {
                    Log.w(TAG, "receiver failed: " + e);
                } finally {
                    pending.finish();
                }
            }
        }).start();
    }
}
