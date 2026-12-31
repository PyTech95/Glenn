package pt.glenntek.app;

import android.content.SharedPreferences;
import android.util.Log;

import androidx.annotation.NonNull;

import com.capacitorjs.plugins.pushnotifications.MessagingService;
import com.google.firebase.messaging.RemoteMessage;

import java.util.Map;

/**
 * Receives the push messages (Firebase Cloud Messaging).
 *
 * An order for this very phone is carried out here, with the app closed and the screen locked,
 * and is never shown as a notification:
 *     device_siren       sound the siren and show the owner's message
 *     device_siren_stop  stop it
 *     device_lock        switch the screen off and ask for the PIN
 *     device_ping        report where the phone is, now
 * (sent by send_command() in backend/app_push.py; each carries the id of the device it is meant for).
 *
 * Everything else (order ready, repair status, alerts about another phone of the same owner) goes on
 * to the normal notification handling of the app.
 */
public class PushService extends MessagingService {
    private static final String TAG = "Glenntek";

    @Override
    public void onMessageReceived(@NonNull RemoteMessage message) {
        Map<String, String> data = message.getData();
        String type = data.get("type");
        if (type == null || !type.startsWith("device_")) {
            super.onMessageReceived(message);
            return;
        }
        String mine = NativeStore.deviceId(this);
        if (mine.isEmpty() || !mine.equals(data.get("device_id")) || !NativeStore.configured(this)) return;
        try {
            order(type, data);
        } catch (Exception e) {
            Log.w(TAG, "order " + type + " failed: " + e);
        }
    }

    private void order(String type, Map<String, String> data) {
        SharedPreferences sp = NativeStore.prefs(this);
        if ("device_siren".equals(type)) {
            SharedPreferences.Editor edit = sp.edit().putBoolean("siren_stop_pending", false);
            if (data.get("lost_message") != null) edit.putString("lost_message", data.get("lost_message"));
            if (data.get("contact_phone") != null) edit.putString("contact_phone", data.get("contact_phone"));
            edit.apply();
            SirenController.start(this, SirenController.REMOTE, true, true, 0);
        } else if ("device_siren_stop".equals(type)) {
            SirenController.stop(this, false);
        } else if ("device_lock".equals(type)) {
            TheftAdminReceiver.lockNow(this);
            Api.ack(this);
        }
        // Every order ends with a report: the owner sees a fresh position, and the answer carries the full state
        // (for example "on alert", which starts the close watch).
        Api.ping(this, Locator.current(this, 6000));
    }

    @Override
    public void onNewToken(@NonNull String token) {
        super.onNewToken(token);
        // Google replaced this phone's address. The server must learn the new one even if the app is not opened.
        Api.registerPush(this, token);
    }
}
