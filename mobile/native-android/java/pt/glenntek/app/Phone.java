package pt.glenntek.app;

import android.Manifest;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.os.BatteryManager;
import android.os.Build;
import android.provider.Settings;

import androidx.core.content.ContextCompat;

/** Small questions about the phone itself. */
public final class Phone {
    private Phone() {}

    /** Battery level 0..100, or -1 when the phone does not say. */
    public static int battery(Context ctx) {
        try {
            BatteryManager bm = (BatteryManager) ctx.getSystemService(Context.BATTERY_SERVICE);
            if (bm == null) return -1;
            int level = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
            return level >= 0 && level <= 100 ? level : -1;
        } catch (Exception e) {
            return -1;
        }
    }

    public static boolean plugged(Context ctx) {
        try {
            Intent status = ctx.getApplicationContext().registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            return status != null && status.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0;
        } catch (Exception e) {
            return false;
        }
    }

    /** True while the lock screen still asks for the PIN, pattern or fingerprint. */
    public static boolean locked(Context ctx) {
        try {
            KeyguardManager km = (KeyguardManager) ctx.getSystemService(Context.KEYGUARD_SERVICE);
            return km != null && km.isDeviceLocked();
        } catch (Exception e) {
            return false;
        }
    }

    public static boolean granted(Context ctx, String permission) {
        return ContextCompat.checkSelfPermission(ctx, permission) == PackageManager.PERMISSION_GRANTED;
    }

    public static boolean camera(Context ctx) { return granted(ctx, Manifest.permission.CAMERA); }

    /** "Display over other apps": what lets Android start the camera while the screen is locked. */
    public static boolean overlay(Context ctx) {
        try {
            return Settings.canDrawOverlays(ctx);
        } catch (Exception e) {
            return false;
        }
    }

    /** Everything a wrong PIN needs in order to be photographed. */
    public static boolean ready(Context ctx) {
        return TheftAdminReceiver.active(ctx) && camera(ctx) && overlay(ctx);
    }

    public static String version(Context ctx) {
        try {
            String name = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).versionName;
            if (name == null) return "";
            return name.length() > 20 ? name.substring(0, 20) : name;
        } catch (Exception e) {
            return "";
        }
    }

    public static String system() {
        String name = "Android " + Build.VERSION.RELEASE;
        return name.length() > 40 ? name.substring(0, 40) : name;
    }
}
