package pt.glenntek.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.util.Log;

import androidx.core.content.ContextCompat;

/**
 * Hears that the phone is being switched off, and tells the server "power_off" in the second or two that are left.
 *
 * From Android 9 on, Android only tells apps that are running at that moment, and only if they asked while
 * running. So everything of the app that runs for a while asks here: the app on screen, the close watch of a
 * phone on alert, the siren. A protected phone whose app is not running cannot report being switched off;
 * the server then sees it go quiet, and BootReceiver reports "device_booted" when it starts again.
 * (Android 8 and older tell SimStateReceiver, declared in the manifest.)
 */
final class ShutdownWatch {
    private static final String TAG = "Glenntek";
    private static BroadcastReceiver receiver;

    private ShutdownWatch() {}

    static synchronized void ensure(Context context) {
        if (receiver != null || Build.VERSION.SDK_INT < Build.VERSION_CODES.P) return;
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        BroadcastReceiver watch = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent intent) {
                if (!NativeStore.protecting(ctx)) return;
                final PendingResult pending = goAsync();
                new Thread(new Runnable() {
                    @Override public void run() {
                        try {
                            Api.eventOrKeep(ctx, "power_off", 3000);
                        } catch (Exception e) {
                            Log.w(TAG, "switch-off report failed: " + e);
                        } finally {
                            pending.finish();
                        }
                    }
                }).start();
            }
        };
        try {
            ContextCompat.registerReceiver(ctx, watch, new IntentFilter(Intent.ACTION_SHUTDOWN), ContextCompat.RECEIVER_NOT_EXPORTED);
            receiver = watch;
        } catch (Exception e) {
            Log.w(TAG, "switch-off watch could not start: " + e);
        }
    }
}
