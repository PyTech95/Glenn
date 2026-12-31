package pt.glenntek.app;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationManager;
import android.app.admin.DevicePolicyManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.WindowManager;

import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.lang.ref.WeakReference;

/**
 * The bridge between the web part of the app (src/lib/native.js) and the phone.
 * The method names here are the ones native.js calls; scripts/check-native.cjs checks that they match.
 */
@CapacitorPlugin(
        name = "GlenntekNative",
        permissions = {
                @Permission(alias = "camera", strings = {Manifest.permission.CAMERA}),
                @Permission(alias = "location", strings = {Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}),
                @Permission(alias = "locationAlways", strings = {"android.permission.ACCESS_BACKGROUND_LOCATION"}),
                @Permission(alias = "notifications", strings = {"android.permission.POST_NOTIFICATIONS"})
        })
public class GlenntekNativePlugin extends Plugin {
    private static WeakReference<GlenntekNativePlugin> running = new WeakReference<>(null);
    private BroadcastReceiver chargerWatch;

    @Override
    public void load() {
        running = new WeakReference<>(this);
        chargerWatch = new BroadcastReceiver() {
            @Override public void onReceive(Context context, Intent intent) {
                JSObject data = new JSObject();
                data.put("plugged", Intent.ACTION_POWER_CONNECTED.equals(intent.getAction()));
                notifyListeners("chargerChange", data);
            }
        };
        IntentFilter filter = new IntentFilter();
        filter.addAction(Intent.ACTION_POWER_CONNECTED);
        filter.addAction(Intent.ACTION_POWER_DISCONNECTED);
        try {
            ContextCompat.registerReceiver(getContext(), chargerWatch, filter, ContextCompat.RECEIVER_NOT_EXPORTED);
        } catch (Exception e) {
            chargerWatch = null;
        }
    }

    @Override
    protected void handleOnDestroy() {
        if (chargerWatch != null) {
            try {
                getContext().unregisterReceiver(chargerWatch);
            } catch (Exception ignored) {
                // never registered
            }
            chargerWatch = null;
        }
    }

    /** Tells the web part of the app that something happened on the phone ("sirenStopped"). */
    static void emit(String event, JSObject data) {
        GlenntekNativePlugin plugin = running.get();
        if (plugin == null) return;
        try {
            plugin.notifyListeners(event, data);
        } catch (Exception ignored) {
            // the web part is not on screen
        }
    }

    // ------------------------------------------------------------------ what the phone can say about itself

    private JSObject status() {
        Context ctx = getContext();
        JSObject o = new JSObject();
        try {
            SharedPreferences sp = NativeStore.prefs(ctx);
            o.put("supported", true);
            o.put("platform", "android");
            o.put("sdk", Build.VERSION.SDK_INT);
            String maker = Build.MANUFACTURER == null ? "" : Build.MANUFACTURER;
            o.put("manufacturer", maker.isEmpty() ? "" : maker.substring(0, 1).toUpperCase() + maker.substring(1));
            o.put("model", Build.MODEL == null ? "" : Build.MODEL);
            o.put("battery", Phone.battery(ctx));
            o.put("plugged", Phone.plugged(ctx));
            // Push messages need Firebase, which is only in the app when google-services.json was there at build time.
            o.put("firebase", ctx.getResources().getIdentifier("google_app_id", "string", ctx.getPackageName()) != 0);
            o.put("auth", !NativeStore.api(ctx).isEmpty() && !NativeStore.token(ctx).isEmpty());
            o.put("enabled", sp.getBoolean("enabled", false));
            o.put("device_id", sp.getString("device_id", ""));
            o.put("threshold", NativeStore.threshold(ctx));
            o.put("admin_active", TheftAdminReceiver.active(ctx));
            o.put("camera", Phone.camera(ctx));
            o.put("location", Locator.allowed(ctx));
            o.put("background_location", Locator.background(ctx));
            o.put("overlay", Phone.overlay(ctx));
            PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
            o.put("battery_unrestricted", pm != null && pm.isIgnoringBatteryOptimizations(ctx.getPackageName()));
            o.put("notifications", NotificationManagerCompat.from(ctx).areNotificationsEnabled());
            boolean fullScreen = true;
            if (Build.VERSION.SDK_INT >= 34) {
                NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
                fullScreen = nm != null && nm.canUseFullScreenIntent();
            }
            o.put("full_screen_intent", fullScreen);
            o.put("pending", Api.hasPending(ctx));
            o.put("siren_active", SirenController.isActive());
            o.put("alert", sp.getBoolean("alert", false));
        } catch (Exception e) {
            o.put("supported", false);
            o.put("error", String.valueOf(e));
        }
        return o;
    }

    @PluginMethod
    public void getStatus(PluginCall call) {
        call.resolve(status());
    }

    @PluginMethod
    public void getDeviceInfo(PluginCall call) {
        call.resolve(status());
    }

    // ------------------------------------------------------------------ what the app tells the phone

    /** {api, token}: where the phone reports and as which account. */
    @PluginMethod
    public void setAuth(PluginCall call) {
        Context ctx = getContext();
        String api = call.getString("api", "");
        String token = call.getString("token", "");
        NativeStore.prefs(ctx).edit().putString("api", api == null ? "" : api).putString("token", token == null ? "" : token).apply();
        if (NativeStore.protecting(ctx)) HeartbeatWorker.schedule(ctx);
        call.resolve();
    }

    /**
     * {device_id, device_key, enabled, threshold, siren_on_intruder, siren_on_sim, lost_message, contact_phone, lang};
     * only what is given changes. device_key comes once, when the phone is protected (see NativeStore.deviceKey).
     */
    @PluginMethod
    public void setConfig(PluginCall call) {
        Context ctx = getContext();
        try {
            JSObject data = call.getData();
            SharedPreferences.Editor edit = NativeStore.prefs(ctx).edit();
            if (data.has("device_id")) {
                String id = call.getString("device_id", "");
                edit.putString("device_id", id == null ? "" : id);
                if (id == null || id.isEmpty()) edit.remove("device_key");         // no device, no key
            }
            String key = call.getString("device_key", "");
            if (key != null && !key.isEmpty()) edit.putString("device_key", key);
            if (data.has("enabled")) edit.putBoolean("enabled", Boolean.TRUE.equals(call.getBoolean("enabled", false)));
            if (data.has("threshold")) {
                Integer threshold = call.getInt("threshold", 3);
                edit.putInt("threshold", Math.max(2, Math.min(5, threshold == null ? 3 : threshold)));
            }
            if (data.has("siren_on_intruder")) edit.putBoolean("siren_on_intruder", !Boolean.FALSE.equals(call.getBoolean("siren_on_intruder", true)));
            if (data.has("siren_on_sim")) edit.putBoolean("siren_on_sim", !Boolean.FALSE.equals(call.getBoolean("siren_on_sim", true)));
            if (data.has("lost_message")) edit.putString("lost_message", call.getString("lost_message", ""));
            if (data.has("contact_phone")) edit.putString("contact_phone", call.getString("contact_phone", ""));
            if (data.has("lang")) edit.putString("lang", "en".equals(call.getString("lang", "pt")) ? "en" : "pt");
            edit.apply();
            Channels.ensure(ctx);
            if (NativeStore.protecting(ctx)) {
                SimWatch.remember(ctx);
                HeartbeatWorker.schedule(ctx);
                Api.refreshPush(ctx);
            } else {
                HeartbeatWorker.cancel(ctx);
                TheftTrackService.stop(ctx);
            }
        } catch (Exception ignored) {
            // the status below says what the phone ended up with
        }
        call.resolve(status());
    }

    /** Signing out: the phone forgets the account and stops protecting. */
    @PluginMethod
    public void clear(PluginCall call) {
        Context ctx = getContext();
        NativeStore.prefs(ctx).edit()
                .remove("token").remove("device_id").remove("device_key").remove("pending").remove("pending_events").remove("alert_raised")
                .putBoolean("enabled", false).putBoolean("alert", false).putBoolean("trail_done", false).putBoolean("siren_stop_pending", false)
                .apply();
        HeartbeatWorker.cancel(ctx);
        TheftTrackService.stop(ctx);
        if (SirenController.isActive()) SirenController.stop(ctx, false);
        call.resolve();
    }

    // ------------------------------------------------------------------ permissions

    @PluginMethod
    public void askPermissions(PluginCall call) {
        requestPermissionForAliases(new String[] {"camera", "location"}, call, "permissionsAnswered");
    }

    @PluginMethod
    public void requestBackgroundLocation(PluginCall call) {
        if (!Locator.allowed(getContext())) {
            requestPermissionForAliases(new String[] {"location"}, call, "permissionsAnswered");
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && !Locator.background(getContext())) {
            // From Android 11 on this opens the app's location page in the phone's settings, where "Allow all the time" is chosen.
            requestPermissionForAliases(new String[] {"locationAlways"}, call, "permissionsAnswered");
        } else {
            call.resolve(status());
        }
    }

    @PluginMethod
    public void requestNotifications(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && !NotificationManagerCompat.from(getContext()).areNotificationsEnabled()) {
            requestPermissionForAliases(new String[] {"notifications"}, call, "permissionsAnswered");
        } else {
            call.resolve(status());
        }
    }

    @PermissionCallback
    private void permissionsAnswered(PluginCall call) {
        call.resolve(status());
    }

    private void open(PluginCall call, Intent intent, Intent otherwise) {
        try {
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(intent);
        } catch (Exception e) {
            try {
                if (otherwise == null) throw e;
                otherwise.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                getContext().startActivity(otherwise);
            } catch (Exception again) {
                call.reject("could not open the settings page");
                return;
            }
        }
        call.resolve();
    }

    private Uri me() { return Uri.parse("package:" + getContext().getPackageName()); }

    private Intent appPage() { return new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, me()); }

    @PluginMethod
    public void openAppSettings(PluginCall call) {
        open(call, appPage(), null);
    }

    /** Android's own "Activate device administrator" page for this app. */
    @PluginMethod
    public void openDeviceAdmin(PluginCall call) {
        Intent intent = new Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN);
        intent.putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, TheftAdminReceiver.component(getContext()));
        intent.putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, NativeStore.text(getContext(),
                "Permite à Glenntek saber quando alguém erra o código de desbloqueio, para fotografar essa pessoa, e bloquear o ecrã quando o pedir à distância.",
                "Lets Glenntek know when someone gets the unlock code wrong, so it can photograph that person, and lock the screen when you ask from afar."));
        try {
            Activity activity = getActivity();
            if (activity != null) {
                activity.startActivity(intent);
            } else {
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                getContext().startActivity(intent);
            }
        } catch (Exception e) {
            call.reject("could not open the device administrator page");
            return;
        }
        call.resolve();
    }

    @PluginMethod
    public void removeDeviceAdmin(PluginCall call) {
        Context ctx = getContext();
        try {
            DevicePolicyManager dpm = (DevicePolicyManager) ctx.getSystemService(Context.DEVICE_POLICY_SERVICE);
            if (dpm != null && dpm.isAdminActive(TheftAdminReceiver.component(ctx))) dpm.removeActiveAdmin(TheftAdminReceiver.component(ctx));
            NativeStore.prefs(ctx).edit().putBoolean("enabled", false).apply();
            HeartbeatWorker.cancel(ctx);
            TheftTrackService.stop(ctx);
        } catch (Exception ignored) {
            // the status below says what is still active
        }
        call.resolve(status());
    }

    /** "Display over other apps": lets the camera start while the screen is locked. */
    @PluginMethod
    public void openOverlaySettings(PluginCall call) {
        open(call, new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, me()), appPage());
    }

    @PluginMethod
    public void requestIgnoreBatteryOptimizations(PluginCall call) {
        Intent list = new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS);
        // The one-tap question only appears for an app whose manifest declares the permission. Google Play allows
        // that to few kinds of app, so the line may have to go one day: then the owner is taken to the list instead.
        if (declares("android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS")) {
            open(call, new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, me()), list);
        } else {
            open(call, list, appPage());
        }
    }

    private boolean declares(String permission) {
        try {
            PackageInfo info = getContext().getPackageManager().getPackageInfo(getContext().getPackageName(), PackageManager.GET_PERMISSIONS);
            if (info.requestedPermissions == null) return false;
            for (String declared : info.requestedPermissions) if (permission.equals(declared)) return true;
        } catch (Exception ignored) {
            // not being able to read our own manifest is treated as "not declared"
        }
        return false;
    }

    /** Android 14 and later: the page where the lost-phone screen is allowed to cover the lock screen. */
    @PluginMethod
    public void openFullScreenIntentSettings(PluginCall call) {
        Intent intent = Build.VERSION.SDK_INT >= 34
                ? new Intent("android.settings.MANAGE_APP_USE_FULL_SCREEN_INTENT", me())
                : new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getContext().getPackageName());
        open(call, intent, appPage());
    }

    // ------------------------------------------------------------------ actions

    @PluginMethod
    public void pingNow(final PluginCall call) {
        final Context ctx = getContext().getApplicationContext();
        new Thread(new Runnable() {
            @Override public void run() {
                boolean ok = false;
                try {
                    Api.flushPending(ctx);
                    ok = Api.ping(ctx, Locator.current(ctx, 8000));
                } catch (Exception ignored) {
                    // reported as not sent
                }
                JSObject result = new JSObject();
                result.put("ok", ok);
                call.resolve(result);
            }
        }).start();
    }

    /** The whole capture once (photos, position, upload), so the owner can see that it works. */
    @PluginMethod
    public void testCapture(PluginCall call) {
        try {
            IntruderCaptureService.start(getContext(), NativeStore.threshold(getContext()), "test");
        } catch (Exception e) {
            call.reject("could not start the capture");
            return;
        }
        call.resolve(new JSObject().put("ok", true));
    }

    @PluginMethod
    public void lockNow(PluginCall call) {
        TheftAdminReceiver.lockNow(getContext());
        call.resolve();
    }

    /** {ui, stoppable, seconds}: see SirenController.start. */
    @PluginMethod
    public void startSiren(PluginCall call) {
        boolean screen = !Boolean.FALSE.equals(call.getBoolean("ui", true));
        boolean canStop = !Boolean.FALSE.equals(call.getBoolean("stoppable", true));
        Integer asked = call.getInt("seconds", 0);
        int seconds = asked == null ? 0 : Math.max(0, Math.min(1800, asked));
        String why = seconds > 0 ? SirenController.TEST : (canStop ? SirenController.REMOTE : SirenController.ALARM);
        SirenController.start(getContext(), why, screen, canStop, seconds);
        call.resolve(new JSObject().put("ok", true));
    }

    @PluginMethod
    public void stopSiren(PluginCall call) {
        SirenController.stop(getContext(), true);
        call.resolve(new JSObject().put("ok", true));
    }

    /** {on}: keeps the screen on while the movement alarm is armed. */
    @PluginMethod
    public void keepAwake(final PluginCall call) {
        final boolean on = Boolean.TRUE.equals(call.getBoolean("on", false));
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override public void run() {
                    if (on) activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    else activity.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            });
        }
        call.resolve();
    }
}
