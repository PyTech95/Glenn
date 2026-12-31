package pt.glenntek.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.telephony.TelephonyManager;
import android.util.Log;

/**
 * Notices that the SIM card was taken out of a protected phone. Checked when Android announces a SIM change
 * (SimStateReceiver), when the phone starts (BootReceiver) and at every check-in (HeartbeatWorker), because
 * some phones do not deliver the announcement to an app that is closed.
 *
 * Only the change from "a SIM is in" to "no SIM in any slot" counts. An eSIM cannot be taken out, and a phone
 * that never had a SIM raises nothing.
 */
public final class SimWatch {
    private static final String TAG = "Glenntek";

    private SimWatch() {}

    /** TRUE: a SIM is in. FALSE: every slot is empty. null: the phone cannot tell right now (it is starting up). */
    static Boolean present(Context ctx) {
        try {
            TelephonyManager tm = (TelephonyManager) ctx.getSystemService(Context.TELEPHONY_SERVICE);
            if (tm == null) return null;
            int slots = 1;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) slots = Math.max(1, tm.getActiveModemCount());
            else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) slots = Math.max(1, tm.getPhoneCount());
            boolean empty = false;
            for (int slot = 0; slot < slots; slot++) {
                int state = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O ? tm.getSimState(slot) : tm.getSimState();
                if (state == TelephonyManager.SIM_STATE_ABSENT) empty = true;
                else if (state != TelephonyManager.SIM_STATE_UNKNOWN) return Boolean.TRUE;
            }
            return empty ? Boolean.FALSE : null;
        } catch (Exception e) {
            return null;
        }
    }

    /** Notes what is in the phone now, without raising anything. Called when protection is switched on. */
    public static void remember(Context ctx) {
        Boolean now = present(ctx);
        if (now != null) NativeStore.prefs(ctx).edit().putBoolean("sim_present", now).apply();
    }

    /** Compares with the last time. Must not be called on the main thread: it reports to the server. */
    public static synchronized void check(Context ctx) {
        Boolean now = present(ctx);
        if (now == null) return;
        SharedPreferences sp = NativeStore.prefs(ctx);
        boolean known = sp.contains("sim_present");
        boolean before = sp.getBoolean("sim_present", false);
        if (known && before && !now) {
            // Some phones say "no SIM" for a moment while they start or change network. Look again before believing it.
            try {
                Thread.sleep(3000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            Boolean again = present(ctx);
            if (again == null || again) return;
        }
        sp.edit().putBoolean("sim_present", now).apply();
        if (!known || !before || now || !NativeStore.protecting(ctx)) return;

        Log.i(TAG, "SIM card removed from a protected phone");
        sp.edit().putBoolean("alert", true).putBoolean("alert_raised", true).putBoolean("trail_done", false).apply();
        if (sp.getBoolean("siren_on_sim", true) && !SirenController.isActive()) {
            sp.edit().putBoolean("siren_stop_pending", false).apply();
            SirenController.start(ctx, SirenController.INTRUDER, true, true, 0);
        }
        // (A photograph only when the phone was already on alert after wrong unlock codes: see IntruderCaptureService.)
        IntruderCaptureService.start(ctx, 0, "sim");
        Api.eventOrKeep(ctx, "sim_removed", 8000);
        TheftTrackService.start(ctx);
    }
}
