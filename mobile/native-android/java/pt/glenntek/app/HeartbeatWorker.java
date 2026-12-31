package pt.glenntek.app;

import android.content.Context;
import android.util.Log;

import androidx.annotation.NonNull;
import androidx.core.os.UserManagerCompat;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import androidx.work.Worker;
import androidx.work.WorkerParameters;

import java.util.concurrent.TimeUnit;

/**
 * The check-in of a protected phone: about every 15 minutes while it has a connection (Android decides the
 * exact moment, and spaces them out when the phone has been lying still for a long time).
 *
 * Each check-in sends what could not be sent before, tells the server where the phone is, and receives the
 * owner's latest instruction. That is how "sound the siren" reaches a phone that push messages cannot reach.
 */
public class HeartbeatWorker extends Worker {
    private static final String TAG = "Glenntek";
    private static final String NAME = "glenntek-check-in";

    public HeartbeatWorker(@NonNull Context context, @NonNull WorkerParameters params) {
        super(context, params);
    }

    @NonNull
    @Override
    public Result doWork() {
        Context ctx = getApplicationContext();
        try {
            if (!NativeStore.protecting(ctx)) return Result.success();
            SimWatch.check(ctx);
            Api.flushPending(ctx);
            Api.ping(ctx, Locator.background(ctx) ? Locator.current(ctx, 10000) : Locator.recent(ctx, 600000));
        } catch (Exception e) {
            Log.w(TAG, "check-in failed: " + e);
        }
        return Result.success();
    }

    public static void schedule(Context context) {
        Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        try {
            if (!UserManagerCompat.isUserUnlocked(ctx)) return;      // not available before the first unlock after a restart
            Constraints online = new Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build();
            PeriodicWorkRequest request = new PeriodicWorkRequest.Builder(HeartbeatWorker.class, 15, TimeUnit.MINUTES)
                    .setConstraints(online)
                    .build();
            WorkManager.getInstance(ctx).enqueueUniquePeriodicWork(NAME, ExistingPeriodicWorkPolicy.KEEP, request);
        } catch (Exception e) {
            Log.w(TAG, "check-in could not be scheduled: " + e);
        }
    }

    public static void cancel(Context context) {
        Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        try {
            if (!UserManagerCompat.isUserUnlocked(ctx)) return;
            WorkManager.getInstance(ctx).cancelUniqueWork(NAME);
        } catch (Exception e) {
            Log.w(TAG, "check-in could not be cancelled: " + e);
        }
    }
}
