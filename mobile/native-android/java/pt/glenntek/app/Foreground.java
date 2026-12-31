package pt.glenntek.app;

import android.app.Notification;
import android.app.Service;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.util.Log;

/**
 * Puts a service in the "foreground", which Android demands within seconds of a service that was started that way.
 *
 * Android refuses some kinds of foreground work depending on the moment:
 *   - the camera, and the location without "Allow all the time", when the service was started while the app
 *     was not on screen (Android 11 and later; from Android 14 the refusal is an error);
 *   - "data sync", "camera" and "media playback" in the first seconds after the phone starts (Android 15),
 *     and "data sync" once it has run six hours in a day.
 * A refusal must not be the end of it: Android kills the whole app when a service that was started as a foreground
 * service never becomes one. So the kinds are tried from the most wanted to the least, and the last resort is a
 * "short service", which needs no permission and gives about three minutes.
 */
final class Foreground {
    private static final String TAG = "Glenntek";
    /** A short service must have stopped by itself before Android's limit of about three minutes. */
    static final long SHORT_MS = 150000;

    private Foreground() {}

    /**
     * @param wanted kinds (ServiceInfo.FOREGROUND_SERVICE_TYPE_...), most wanted first; zeros are skipped
     * @return the kind that was accepted; 0 on Android 9 and older, which has no kinds; -1 when Android accepted none
     */
    static int enter(Service service, int id, Notification notification, int... wanted) {
        String name = service.getClass().getSimpleName();
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            try {
                service.startForeground(id, notification);
                return 0;
            } catch (Exception e) {
                Log.w(TAG, name + " could not go to the foreground: " + e);
                return -1;
            }
        }
        int tried = 0;
        for (int kind : wanted) {
            if (kind == 0 || kind == tried) continue;
            tried = kind;
            try {
                service.startForeground(id, notification, kind);
                return kind;
            } catch (Exception e) {
                Log.w(TAG, name + ": foreground kind " + kind + " refused: " + e);
            }
        }
        if (Build.VERSION.SDK_INT >= 34) {
            try {
                service.startForeground(id, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SHORT_SERVICE);
                return ServiceInfo.FOREGROUND_SERVICE_TYPE_SHORT_SERVICE;
            } catch (Exception e) {
                Log.w(TAG, name + ": short service refused: " + e);
            }
        }
        return -1;
    }

    static boolean isShort(int kind) {
        return Build.VERSION.SDK_INT >= 34 && kind == ServiceInfo.FOREGROUND_SERVICE_TYPE_SHORT_SERVICE;
    }

    /** Whether a service that entered the foreground as `kind` may open the camera (before Android 10 there were no kinds). */
    static boolean camera(int kind) {
        return kind == 0 || (kind > 0 && (kind & ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA) != 0);
    }
}
