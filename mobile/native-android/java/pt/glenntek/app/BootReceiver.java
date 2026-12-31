package pt.glenntek.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.SystemClock;
import android.util.Log;

/**
 * The phone has started. A protected phone that was switched off and on again says so ("device_booted"):
 * switching a stolen phone off is the first thing a thief does.
 *
 * Android announces the start twice: once before the PIN has been typed (LOCKED_BOOT_COMPLETED) and once after.
 * The report goes out at the first chance and only once per start.
 */
public class BootReceiver extends BroadcastReceiver {
    private static final String TAG = "Glenntek";

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) return;
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        final boolean unlocked = Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction());
        if (!NativeStore.protecting(ctx)) return;
        final PendingResult pending = goAsync();
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    SharedPreferences sp = NativeStore.prefs(ctx);
                    long startedAt = System.currentTimeMillis() - SystemClock.elapsedRealtime();     // when this start began
                    if (Math.abs(startedAt - sp.getLong("boot_reported", 0)) > 120000) {
                        sp.edit().putLong("boot_reported", startedAt).putInt("failed", 0).apply();
                        Api.eventOrKeep(ctx, "device_booted", 6000);
                    }
                    SimWatch.check(ctx);
                    if (unlocked) {
                        Api.flushPending(ctx);
                        HeartbeatWorker.schedule(ctx);
                    }
                } catch (Exception e) {
                    Log.w(TAG, "start report failed: " + e);
                } finally {
                    pending.finish();
                }
            }
        }).start();
    }
}
