package pt.glenntek.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.content.Context;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Looper;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** Where the phone is. Uses Android's own location service, so the app needs no Google Play library for it. */
public final class Locator {
    private static final float GOOD_ENOUGH_METRES = 60f;

    private Locator() {}

    public static boolean allowed(Context ctx) {
        return Phone.granted(ctx, Manifest.permission.ACCESS_FINE_LOCATION) || Phone.granted(ctx, Manifest.permission.ACCESS_COARSE_LOCATION);
    }

    /** "Allow all the time": the phone may be located while the app is closed. */
    public static boolean background(Context ctx) {
        if (!allowed(ctx)) return false;
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.Q || Phone.granted(ctx, Manifest.permission.ACCESS_BACKGROUND_LOCATION);
    }

    static List<String> providers(LocationManager lm) {
        List<String> found = new ArrayList<>();
        for (String provider : new String[] {"fused", LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
            try {
                if (lm.getAllProviders().contains(provider) && lm.isProviderEnabled(provider)) found.add(provider);
            } catch (Exception ignored) {
                // this phone does not have that provider
            }
        }
        return found;
    }

    /** The newest position the phone already has, however old. */
    @SuppressLint("MissingPermission")
    public static Location last(Context ctx) {
        if (!allowed(ctx)) return null;
        try {
            LocationManager lm = (LocationManager) ctx.getApplicationContext().getSystemService(Context.LOCATION_SERVICE);
            if (lm == null) return null;
            Location best = null;
            for (String provider : new String[] {"fused", LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER, LocationManager.PASSIVE_PROVIDER}) {
                try {
                    Location l = lm.getLastKnownLocation(provider);
                    if (l != null && (best == null || l.getTime() > best.getTime())) best = l;
                } catch (Exception ignored) {
                    // provider missing or not allowed
                }
            }
            return best;
        } catch (Exception e) {
            return null;
        }
    }

    /** The same, but only if it is recent enough to be called "where the phone is now". */
    public static Location recent(Context ctx, long maxAgeMs) {
        Location l = last(ctx);
        if (l == null) return null;
        return System.currentTimeMillis() - l.getTime() <= maxAgeMs ? l : null;
    }

    /**
     * Asks the phone for a new position and waits up to timeoutMs for it.
     * Falls back to a position from the last ten minutes. Must not be called on the main thread.
     */
    @SuppressLint("MissingPermission")
    public static Location current(Context ctx, long timeoutMs) {
        if (!allowed(ctx)) return null;
        if (Looper.myLooper() == Looper.getMainLooper()) return recent(ctx, 600000);
        LocationManager lm;
        try {
            lm = (LocationManager) ctx.getApplicationContext().getSystemService(Context.LOCATION_SERVICE);
        } catch (Exception e) {
            return null;
        }
        if (lm == null) return null;
        final CountDownLatch enough = new CountDownLatch(1);
        final Location[] best = new Location[1];
        final LocationListener listener = new LocationListener() {
            @Override public void onLocationChanged(Location l) {
                if (l == null) return;
                synchronized (best) {
                    if (best[0] == null || !l.hasAccuracy() || !best[0].hasAccuracy() || l.getAccuracy() <= best[0].getAccuracy()) best[0] = l;
                }
                if (l.hasAccuracy() && l.getAccuracy() <= GOOD_ENOUGH_METRES) enough.countDown();
            }
            @Override public void onStatusChanged(String provider, int status, Bundle extras) {}
            @Override public void onProviderEnabled(String provider) {}
            @Override public void onProviderDisabled(String provider) {}
        };
        boolean asked = false;
        for (String provider : providers(lm)) {
            try {
                lm.requestLocationUpdates(provider, 0L, 0f, listener, Looper.getMainLooper());
                asked = true;
            } catch (Exception ignored) {
                // not allowed from the background, or the provider went away
            }
        }
        if (asked) {
            try {
                enough.await(timeoutMs, TimeUnit.MILLISECONDS);
            } catch (InterruptedException ignored) {
                Thread.currentThread().interrupt();
            }
            try {
                lm.removeUpdates(listener);
            } catch (Exception ignored) {
                // already gone
            }
        }
        synchronized (best) {
            if (best[0] != null) return best[0];
        }
        return recent(ctx, 600000);
    }
}
