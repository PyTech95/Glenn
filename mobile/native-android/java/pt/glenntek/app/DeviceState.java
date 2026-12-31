package pt.glenntek.app;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

/**
 * Carries out what the server says this phone must be doing (the "state" in every answer; see device_state()
 * in backend/app_devices.py):
 *
 *   locked        the phone is on alert (wrong PINs, SIM removed, or marked as lost): follow its movements
 *   siren_active  sound the siren
 *   lock_now      switch the screen off and ask for the PIN again
 *
 * It also keeps the owner's settings fresh on the phone, so they apply with no connection at all.
 */
public final class DeviceState {
    private DeviceState() {}

    public static void apply(final Context context, JSONObject state) {
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        SharedPreferences sp = NativeStore.prefs(ctx);
        boolean alert = state.optBoolean("locked", false);
        boolean siren = state.optBoolean("siren_active", false);

        SharedPreferences.Editor edit = sp.edit();
        edit.putString("lost_message", state.optString("lost_message", ""));
        edit.putString("contact_phone", state.optString("contact_phone", ""));
        edit.putInt("threshold", Math.max(2, Math.min(5, state.optInt("threshold", 3))));
        edit.putBoolean("siren_on_intruder", state.optBoolean("siren_on_intruder", true));
        edit.putBoolean("siren_on_sim", state.optBoolean("siren_on_sim", true));
        edit.putBoolean("alert", alert);
        if (alert) edit.putBoolean("alert_raised", false);            // the server knows about the alert this phone raised
        if (!alert) edit.putBoolean("trail_done", false);
        if (!siren) edit.putBoolean("siren_stop_pending", false);     // the server knows the siren is off
        edit.apply();

        if (state.optBoolean("lock_now", false)) {
            TheftAdminReceiver.lockNow(ctx);
            new Thread(new Runnable() {
                @Override public void run() { Api.ack(ctx); }
            }).start();
        }

        if (siren) {
            if (SirenController.isActive()) {
                SirenController.confirmedByServer();
            } else if (!sp.getBoolean("siren_stop_pending", false)) {
                // (Not while the phone waits to tell the server that its owner silenced the siren on the phone itself.)
                SirenController.start(ctx, SirenController.REMOTE, true, true, 0);
            }
        } else if (SirenController.isActive() && SirenController.stopsWithServer()) {
            SirenController.stop(ctx, false);
        }

        if (alert) {
            // The close watch runs once per alert; afterwards the quarter-hourly check-in carries on.
            if (!sp.getBoolean("trail_done", false)) TheftTrackService.start(ctx);
        } else {
            TheftTrackService.stop(ctx);
        }
    }
}
