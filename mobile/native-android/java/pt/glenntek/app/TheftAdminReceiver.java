package pt.glenntek.app;

import android.app.admin.DeviceAdminReceiver;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.util.Log;

/**
 * Android tells this receiver about every wrong PIN, pattern or password on the lock screen
 * (policy "watch-login" in res/xml/device_admin.xml). After the number of wrong attempts the owner chose,
 * the phone photographs whoever is holding it, notes where it is, sounds the siren if the owner wants that,
 * and reports to the Glenntek account.
 *
 * The same permission lets the app switch the screen off and ask for the PIN again (policy "force-lock"),
 * used by "Lock" in the app on another phone.
 *
 * The owner gives this permission in the app (Protection > Device administrator) and can take it back there
 * or in the phone's settings at any time.
 */
public class TheftAdminReceiver extends DeviceAdminReceiver {
    private static final String TAG = "Glenntek";
    private static final long BETWEEN_CAPTURES_MS = 20000;      // a burst of wrong attempts is one capture

    public static ComponentName component(Context ctx) {
        return new ComponentName(ctx.getApplicationContext() != null ? ctx.getApplicationContext() : ctx, TheftAdminReceiver.class);
    }

    public static boolean active(Context ctx) {
        try {
            DevicePolicyManager dpm = (DevicePolicyManager) ctx.getSystemService(Context.DEVICE_POLICY_SERVICE);
            return dpm != null && dpm.isAdminActive(component(ctx));
        } catch (Exception e) {
            return false;
        }
    }

    /** Switches the screen off; the phone then asks for its PIN again. */
    public static void lockNow(Context ctx) {
        try {
            DevicePolicyManager dpm = (DevicePolicyManager) ctx.getSystemService(Context.DEVICE_POLICY_SERVICE);
            if (dpm != null && dpm.isAdminActive(component(ctx))) dpm.lockNow();
            else Log.w(TAG, "lock skipped: device administrator is not active");
        } catch (Exception e) {
            Log.w(TAG, "lock failed: " + e);
        }
    }

    @Override
    public CharSequence onDisableRequested(Context ctx, Intent intent) {
        return NativeStore.text(ctx,
                "A Glenntek deixa de fotografar quem errar o código e de bloquear o ecrã à distância.",
                "Glenntek will stop photographing wrong unlock attempts and can no longer lock the screen from afar.");
    }

    @Override
    public void onPasswordFailed(Context ctx, Intent intent) {
        SharedPreferences sp = NativeStore.prefs(ctx);
        int wrong = sp.getInt("failed", 0) + 1;
        sp.edit().putInt("failed", wrong).apply();
        if (!NativeStore.protecting(ctx)) return;
        if (wrong < NativeStore.threshold(ctx)) return;
        long now = System.currentTimeMillis();
        if (now - sp.getLong("last_capture", 0) < BETWEEN_CAPTURES_MS) return;
        sp.edit().putLong("last_capture", now).apply();
        Log.i(TAG, "wrong unlock attempt " + wrong + ": capturing");
        // Everything is started from right here, while Android is delivering its "wrong code" report: this is one of
        // the few moments at which a locked phone lets a service use the camera and the location. The close watch
        // started now keeps both for its half hour; started later, from the server's answer, it would get neither.
        sp.edit().putBoolean("alert", true).putBoolean("alert_raised", true).putBoolean("trail_done", false).apply();
        IntruderCaptureService.start(ctx, wrong, "unlock");
        TheftTrackService.startFresh(ctx);
        // The siren does not wait for the server: a stolen phone often has no connection.
        if (sp.getBoolean("siren_on_intruder", true) && !SirenController.isActive()) {
            sp.edit().putBoolean("siren_stop_pending", false).apply();
            SirenController.start(ctx, SirenController.INTRUDER, true, true, 0);
        }
    }

    @Override
    public void onPasswordSucceeded(Context ctx, Intent intent) {
        NativeStore.prefs(ctx).edit().putInt("failed", 0).apply();
        // The right code was typed: it is the owner. (An unlock by fingerprint is caught by SirenService.)
        if (SirenController.isActive() && SirenController.stoppable()) SirenController.stop(ctx, true);
    }
}
