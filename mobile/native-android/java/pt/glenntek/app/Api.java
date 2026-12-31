package pt.glenntek.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.location.Location;
import android.text.TextUtils;
import android.util.Log;

import com.google.android.gms.tasks.OnSuccessListener;
import com.google.firebase.messaging.FirebaseMessaging;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/**
 * Talks to the Glenntek API from the phone's own services, with the app closed or the screen locked.
 * The address and the account's token come from the app (GlenntekNativePlugin.setAuth).
 *
 * Every report from this phone ("ping", "intruder", "theft-event") is answered with a "state":
 * what the owner wants the phone to do now. DeviceState carries it out.
 */
public final class Api {
    private static final String TAG = "Glenntek";
    private static final int MAX_QUEUED_EVENTS = 6;
    /** The HTTP status of this thread's last request; 0 when it did not reach the server at all. */
    private static final ThreadLocal<Integer> LAST_STATUS = new ThreadLocal<>();

    private Api() {}

    /** True when the server answered the last request with "this can never be accepted", so sending it again is pointless. */
    private static boolean refusedForGood() {
        Integer status = LAST_STATUS.get();
        return status != null && (status == 400 || status == 404 || status == 409 || status == 413 || status == 422);
    }

    /** Sends one request. Returns the answer's text, or null when it did not get through or was refused. */
    static String request(Context ctx, String method, String path, String json, int timeoutMs) {
        String api = NativeStore.api(ctx);
        String token = NativeStore.token(ctx);
        String key = NativeStore.deviceKey(ctx);
        LAST_STATUS.set(0);
        if (api.isEmpty() || (token.isEmpty() && key.isEmpty())) return null;
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(api + path).openConnection();
            c.setRequestMethod(method);
            c.setConnectTimeout(timeoutMs);
            c.setReadTimeout(timeoutMs + 5000);
            if (!token.isEmpty()) c.setRequestProperty("Authorization", "Bearer " + token);
            if (!key.isEmpty()) c.setRequestProperty("X-Device-Key", key);      // see reporting_phone() in backend/app_devices.py
            c.setRequestProperty("Accept", "application/json");
            if (json != null) {
                byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
                c.setRequestProperty("Content-Type", "application/json");
                c.setDoOutput(true);
                c.setFixedLengthStreamingMode(bytes.length);
                OutputStream out = c.getOutputStream();
                out.write(bytes);
                out.flush();
                out.close();
            }
            int code = c.getResponseCode();
            LAST_STATUS.set(code);
            if (code < 200 || code >= 300) {
                Log.w(TAG, method + " " + path + " -> HTTP " + code);
                return null;
            }
            return read(c.getInputStream());
        } catch (Exception e) {
            Log.w(TAG, method + " " + path + " failed: " + e);
            return null;
        } finally {
            if (c != null) {
                try {
                    c.disconnect();
                } catch (Exception ignored) {
                    // nothing to close
                }
            }
        }
    }

    private static String read(InputStream in) {
        StringBuilder text = new StringBuilder();
        try {
            BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8));
            char[] buffer = new char[4096];
            int n;
            while ((n = reader.read(buffer)) > 0) text.append(buffer, 0, n);
            reader.close();
        } catch (Exception ignored) {
            // an answer cut short still counts as delivered
        }
        return text.toString();
    }

    /** A report about this phone. Returns the answer (already acted upon), or null if it could not be sent. */
    static JSONObject report(Context ctx, String what, JSONObject body, int timeoutMs) {
        String id = NativeStore.deviceId(ctx);
        if (id.isEmpty()) return null;
        String answer = request(ctx, "POST", "/devices/" + id + "/" + what, body.toString(), timeoutMs);
        if (answer == null) return null;
        JSONObject parsed;
        try {
            parsed = new JSONObject(answer);
        } catch (Exception e) {
            return new JSONObject();
        }
        JSONObject state = parsed.optJSONObject("state");
        if (state != null) DeviceState.apply(ctx, state);
        return parsed;
    }

    static void putLocation(JSONObject body, Location where) throws Exception {
        if (where == null) return;
        body.put("latitude", where.getLatitude());
        body.put("longitude", where.getLongitude());
    }

    /** "I am here and alive." Also how the phone learns of an order that no push message delivered. */
    public static boolean ping(Context ctx, Location where) {
        if (!NativeStore.configured(ctx)) return false;
        SharedPreferences sp = NativeStore.prefs(ctx);
        try {
            JSONObject body = new JSONObject();
            putLocation(body, where);
            if (where != null && where.hasAccuracy()) body.put("accuracy", (double) where.getAccuracy());
            int battery = Phone.battery(ctx);
            if (battery >= 0) body.put("battery", battery);
            body.put("protection_ready", Phone.ready(ctx));
            body.put("app_version", Phone.version(ctx));
            body.put("os", Phone.system());
            // Google's current address for this phone, so the owner's orders keep finding it (it can change at any time).
            String push = sp.getString("push_token", "");
            if (push.length() >= 20 && push.length() <= 400) body.put("push_token", push);
            // The phone went on alert by itself (wrong codes, SIM removed) and the server may not have heard yet:
            // without this, an answer that still says "no alert" would end the close watch that has just begun.
            if (sp.getBoolean("alert_raised", false)) body.put("on_alert", true);
            // The siren was silenced on the phone itself: the server must stop asking for it.
            if (sp.getBoolean("siren_stop_pending", false)) body.put("siren_stopped", true);
            // ...or the phone started it by itself (wrong PINs, SIM removed): the server must show it as sounding.
            else if (SirenController.isActive() && SirenController.partOfAlert()) body.put("siren_sounding", true);
            if (report(ctx, "ping", body, 12000) == null) return false;
            sp.edit().putLong("last_ping", System.currentTimeMillis()).apply();
            return true;
        } catch (Exception e) {
            Log.w(TAG, "ping failed: " + e);
            return false;
        }
    }

    /** The screen was locked as ordered. */
    public static void ack(Context ctx) {
        String id = NativeStore.deviceId(ctx);
        if (!id.isEmpty()) request(ctx, "POST", "/devices/" + id + "/ack", "{}", 8000);
    }

    /** "sim_removed", "power_off" or "device_booted". `late` marks one that is sent long after it happened. */
    static boolean event(Context ctx, String type, Location where, boolean late, int timeoutMs) {
        try {
            JSONObject body = new JSONObject();
            body.put("type", type);
            putLocation(body, where);
            if (late) body.put("late", true);
            return report(ctx, "theft-event", body, timeoutMs) != null;
        } catch (Exception e) {
            return false;
        }
    }

    /** Sends the event now, or keeps it for the next time there is a connection. */
    public static void eventOrKeep(Context ctx, String type, int timeoutMs) {
        if (!NativeStore.protecting(ctx)) return;
        if (event(ctx, type, Locator.recent(ctx, 600000), false, timeoutMs)) return;
        synchronized (Api.class) {
            SharedPreferences sp = NativeStore.prefs(ctx);
            List<String> queue = new ArrayList<>();
            for (String kept : sp.getString("pending_events", "").split(",")) {
                if (!kept.isEmpty()) queue.add(kept);
            }
            if (queue.isEmpty() || !queue.get(queue.size() - 1).equals(type)) queue.add(type);
            while (queue.size() > MAX_QUEUED_EVENTS) queue.remove(0);
            sp.edit().putString("pending_events", TextUtils.join(",", queue)).apply();
        }
    }

    /** Keeps a capture (photos included) that could not be uploaded. Only the newest one is kept. */
    static void keepCapture(Context ctx, String body) {
        synchronized (Api.class) {
            NativeStore.prefs(ctx).edit().putString("pending", body).apply();
        }
    }

    public static boolean hasPending(Context ctx) {
        SharedPreferences sp = NativeStore.prefs(ctx);
        return !sp.getString("pending", "").isEmpty() || !sp.getString("pending_events", "").isEmpty();
    }

    /** Sends what could not be sent when it happened. Call from a background thread. */
    public static void flushPending(Context ctx) {
        if (!NativeStore.configured(ctx)) return;
        synchronized (Api.class) {
            SharedPreferences sp = NativeStore.prefs(ctx);
            String capture = sp.getString("pending", "");
            if (!capture.isEmpty()) {
                try {
                    JSONObject body = new JSONObject(capture);
                    body.put("late", true);
                    if (report(ctx, "intruder", body, 25000) != null || refusedForGood()) sp.edit().remove("pending").apply();
                } catch (Exception e) {
                    sp.edit().remove("pending").apply();      // it cannot be read any more
                }
            }
            String events = sp.getString("pending_events", "");
            if (!events.isEmpty()) {
                List<String> left = new ArrayList<>();
                for (String type : events.split(",")) {
                    if (type.isEmpty()) continue;
                    if (!event(ctx, type, null, true, 8000) && !refusedForGood()) left.add(type);
                }
                sp.edit().putString("pending_events", TextUtils.join(",", left)).apply();
            }
        }
    }

    /**
     * Asks Google for this phone's push address and gives it to the server. Orders from the owner are silent
     * messages, which need no notification permission; only notifications that show something do.
     * Does nothing in a build without Firebase (no google-services.json).
     */
    public static void refreshPush(Context context) {
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        try {
            if (ctx.getResources().getIdentifier("google_app_id", "string", ctx.getPackageName()) == 0) return;
            if (!NativeStore.configured(ctx) && NativeStore.token(ctx).isEmpty()) return;
            FirebaseMessaging.getInstance().getToken().addOnSuccessListener(new OnSuccessListener<String>() {
                @Override public void onSuccess(final String pushToken) {
                    new Thread(new Runnable() {
                        @Override public void run() { registerPush(ctx, pushToken); }
                    }).start();
                }
            });
        } catch (Exception e) {
            Log.w(TAG, "push address not available: " + e);
        }
    }

    /** Push messages for this phone go to the account signed in on it; orders for this device go to this token. */
    public static void registerPush(Context ctx, String pushToken) {
        if (pushToken == null || pushToken.isEmpty()) return;
        NativeStore.prefs(ctx).edit().putString("push_token", pushToken).apply();      // also sent with every report (see ping)
        if (NativeStore.token(ctx).isEmpty()) return;                                   // the account is signed out here: the report carries it
        try {
            JSONObject body = new JSONObject();
            body.put("token", pushToken);
            body.put("platform", "android");
            String id = NativeStore.deviceId(ctx);
            if (!id.isEmpty() && NativeStore.enabled(ctx)) body.put("device_id", id);
            request(ctx, "POST", "/push/register", body.toString(), 10000);
        } catch (Exception e) {
            Log.w(TAG, "push registration failed: " + e);
        }
    }
}
