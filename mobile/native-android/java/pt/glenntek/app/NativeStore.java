package pt.glenntek.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;

/**
 * What the phone itself remembers so that protection works with the app closed:
 * the account it reports to, which protected device it is, and how protection is set.
 *
 * Written by the app through GlenntekNativePlugin (setAuth / setConfig) and by the server's answers (DeviceState).
 *
 * It is kept in "device protected" storage, the part of the phone that can be read after a restart
 * before the owner has typed the PIN. That is what lets a wrong PIN be photographed on a phone
 * that was switched off and on again.
 */
public final class NativeStore {
    public static final String PREFS = "glenntek_native";

    private NativeStore() {}

    public static SharedPreferences prefs(Context ctx) {
        Context app = ctx.getApplicationContext() != null ? ctx.getApplicationContext() : ctx;
        Context store = Build.VERSION.SDK_INT >= Build.VERSION_CODES.N ? app.createDeviceProtectedStorageContext() : app;
        return store.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    public static String api(Context ctx) { return prefs(ctx).getString("api", ""); }
    public static String token(Context ctx) { return prefs(ctx).getString("token", ""); }
    public static String deviceId(Context ctx) { return prefs(ctx).getString("device_id", ""); }
    public static boolean enabled(Context ctx) { return prefs(ctx).getBoolean("enabled", false); }

    /**
     * The key this phone was given when it was protected. Its reports are accepted with it even after the
     * account's sign-in on this phone has ended, as happens when the owner of a stolen phone changes the password.
     */
    public static String deviceKey(Context ctx) { return prefs(ctx).getString("device_key", ""); }

    /** The phone knows where to report and as which device. */
    public static boolean configured(Context ctx) {
        return !api(ctx).isEmpty() && (!token(ctx).isEmpty() || !deviceKey(ctx).isEmpty()) && !deviceId(ctx).isEmpty();
    }

    /** Protection is switched on and can report. */
    public static boolean protecting(Context ctx) { return enabled(ctx) && configured(ctx); }

    /** The app's language, for the few words the phone shows by itself. */
    public static String text(Context ctx, String portuguese, String english) {
        return "en".equals(prefs(ctx).getString("lang", "pt")) ? english : portuguese;
    }

    public static int threshold(Context ctx) {
        return Math.max(2, Math.min(5, prefs(ctx).getInt("threshold", 3)));
    }
}
