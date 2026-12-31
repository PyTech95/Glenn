package pt.glenntek.app;

import android.app.Notification;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.ImageFormat;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.location.Location;
import android.media.Image;
import android.media.ImageReader;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.Looper;
import android.util.Base64;
import android.util.Log;
import android.util.Range;
import android.util.Rational;
import android.util.Size;

import androidx.core.app.NotificationCompat;
import androidx.core.content.ContextCompat;

import org.json.JSONObject;

import java.nio.ByteBuffer;
import java.util.Collections;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Takes the photographs. Started
 *   - by TheftAdminReceiver after too many wrong unlock attempts            (source "unlock")
 *   - by SimWatch when the SIM card is taken out                           (source "sim")
 *   - by TheftTrackService every five minutes while the phone is on alert  (source "trail")
 *   - by "Test capture" in the app                                         (source "test")
 *
 * What it does:
 *   1. becomes a foreground service: Android only lets a foreground service use the camera
 *      while the app is closed or the phone is locked - and only one that was started at a moment Android accepts:
 *      with the app on screen, or while Android reports a wrong unlock code (TheftAdminReceiver), or while the
 *      close watch started at such a moment is still running (TheftTrackService). At other moments (a SIM card
 *      taken out of a phone that was not on alert) the camera stays closed and the report goes without a photograph;
 *   2. asks the phone where it is, while the camera works;
 *   3. photographs with the FRONT camera and then with the BACK camera, without showing anything on the screen
 *      (a phone cannot open both at once);
 *   4. sends photos, position and the number of wrong attempts to /devices/{id}/intruder;
 *   5. stops. If there is no connection, the capture is kept and sent later (Api.flushPending).
 *
 * The camera part comes from the NekSathi app, where it was tuned on real phones: the first frames of a camera
 * are black or washed out, so several frames are read and the best exposed one is kept.
 */
public class IntruderCaptureService extends Service {
    private static final String TAG = "Glenntek";
    private static final int NOTIFICATION = 51001;
    private static final long CAMERA_TIMEOUT_MS = 10000;     // per camera
    private static final long SETTLE_FRONT_MS = 2600;        // time for the exposure to settle
    private static final long SETTLE_BACK_MS = 3200;
    private static final int MIN_BRIGHTNESS = 30;            // 0..255; darker frames count as black

    private HandlerThread thread;
    private Handler handler;

    // one camera at a time
    private CameraDevice camera;
    private CameraCaptureSession session;
    private ImageReader reader;
    private long sessionStart;
    private int framesSeen;
    private volatile byte[] bestFrame;
    private volatile int bestBrightness = -1;
    private volatile byte[] lastFrame;
    private int stageFacing = CameraCharacteristics.LENS_FACING_FRONT;
    private AtomicBoolean stageDone = new AtomicBoolean(false);
    private Runnable stageTimeout;

    private int attempt = 1;
    private String source = "unlock";
    private volatile Location located;
    private Thread locating;
    private final AtomicBoolean finished = new AtomicBoolean(false);
    private boolean entered;

    private interface Shot { void done(byte[] jpeg); }

    public static void start(Context context, final int attemptCount, final String source) {
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        Intent intent = new Intent(ctx, IntruderCaptureService.class);
        intent.putExtra("attempt", attemptCount);
        intent.putExtra("source", source);
        try {
            ContextCompat.startForegroundService(ctx, intent);
        } catch (Exception e) {
            // Android refused to start a service from the background ("Display over other apps" is off).
            // The attempt is still reported, without a photograph.
            Log.w(TAG, "capture service refused, reporting without photo: " + e);
            new Thread(new Runnable() {
                @Override public void run() { upload(ctx, null, null, attemptCount, source, Locator.recent(ctx, 600000)); }
            }).start();
        }
    }

    @Override public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        boolean cameraAllowed = Phone.camera(this);
        goForeground(cameraAllowed);
        if (thread != null) return START_NOT_STICKY;           // a capture is already under way
        attempt = intent != null ? intent.getIntExtra("attempt", 1) : 1;
        String from = intent != null ? intent.getStringExtra("source") : null;
        source = from == null ? "unlock" : from;

        thread = new HandlerThread("glenntek-capture");
        thread.start();
        handler = new Handler(thread.getLooper());
        locating = new Thread(new Runnable() {
            @Override public void run() { located = Locator.current(IntruderCaptureService.this, 8000); }
        });
        locating.start();

        if (!cameraAllowed) {
            Log.w(TAG, "camera permission missing: reporting without photo");
            finish(null, null);
            return START_NOT_STICKY;
        }
        capture(CameraCharacteristics.LENS_FACING_FRONT, new Shot() {
            @Override public void done(final byte[] front) {
                if (!hasCamera(CameraCharacteristics.LENS_FACING_BACK)) {
                    finish(front, null);
                    return;
                }
                capture(CameraCharacteristics.LENS_FACING_BACK, new Shot() {
                    @Override public void done(byte[] back) { finish(front, back); }
                });
            }
        });
        return START_NOT_STICKY;
    }

    // ---- the line Android requires while the service runs; hidden on the lock screen
    private void goForeground(boolean cameraAllowed) {
        if (entered) return;            // once per run: asking again makes Android judge the moment again
        entered = true;
        Channels.ensure(this);
        Notification notification = new NotificationCompat.Builder(this, Channels.PROTECTION)
                .setSmallIcon(R.drawable.ic_stat_glenntek)
                .setContentTitle("Glenntek")
                .setContentText(NativeStore.text(this, "Proteção ativa", "Protection active"))
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .setVisibility(NotificationCompat.VISIBILITY_SECRET)
                .setOngoing(true)
                .build();
        int camera = cameraAllowed ? ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA : 0;
        int location = Locator.allowed(this) ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0;
        // Camera and location when Android accepts them at this moment; the location alone when the owner chose
        // "Allow all the time"; otherwise a plain upload, so that at least the attempt itself is reported.
        int kind = Foreground.enter(this, NOTIFICATION, notification, camera | location, location, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        if (kind < 0 || Foreground.isShort(kind)) {
            // Little time: make sure the service is gone before Android's limit, whatever the capture is doing.
            new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
                @Override public void run() { stopSelf(); }
            }, Foreground.SHORT_MS);
        }
    }

    // ---- camera
    private boolean hasCamera(int facing) {
        try {
            CameraManager cm = (CameraManager) getSystemService(Context.CAMERA_SERVICE);
            if (cm == null) return false;
            for (String id : cm.getCameraIdList()) {
                Integer f = cm.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
                if (f != null && f == facing) return true;
            }
        } catch (Exception ignored) {
            // no camera service
        }
        return false;
    }

    /** Takes one photograph with the camera on that side. `shot.done` is called exactly once; the picture may be null. */
    private void capture(final int facing, final Shot shot) {
        camera = null;
        session = null;
        reader = null;
        framesSeen = 0;
        lastFrame = null;
        sessionStart = 0;
        bestFrame = null;
        bestBrightness = -1;
        stageFacing = facing;
        stageDone = new AtomicBoolean(false);
        final AtomicBoolean done = stageDone;
        final Shot once = new Shot() {
            @Override public void done(byte[] jpeg) {
                if (!done.compareAndSet(false, true)) return;
                if (stageTimeout != null && handler != null) handler.removeCallbacks(stageTimeout);
                closeCamera();
                shot.done(jpeg);
            }
        };
        stageTimeout = new Runnable() {
            @Override public void run() { once.done(bestFrame != null ? bestFrame : lastFrame); }
        };
        handler.postDelayed(stageTimeout, CAMERA_TIMEOUT_MS);
        try {
            open(facing, once);
        } catch (Exception e) {
            Log.w(TAG, "camera " + facing + " could not be opened: " + e);
            once.done(lastFrame);
        }
    }

    private void open(final int facing, final Shot once) throws Exception {
        CameraManager cm = (CameraManager) getSystemService(Context.CAMERA_SERVICE);
        if (cm == null) throw new IllegalStateException("no camera service");
        String wanted = null;
        String any = null;
        CameraCharacteristics wantedInfo = null;
        CameraCharacteristics anyInfo = null;
        for (String id : cm.getCameraIdList()) {
            CameraCharacteristics info = cm.getCameraCharacteristics(id);
            Integer f = info.get(CameraCharacteristics.LENS_FACING);
            if (any == null) {
                any = id;
                anyInfo = info;
            }
            if (f != null && f == facing) {
                wanted = id;
                wantedInfo = info;
                break;
            }
        }
        // A phone with a single camera: use it for the "front" picture. The back picture needs a real back camera.
        final String id = wanted != null ? wanted : (facing == CameraCharacteristics.LENS_FACING_FRONT ? any : null);
        final CameraCharacteristics info = wantedInfo != null ? wantedInfo : anyInfo;
        if (id == null || info == null) {
            once.done(null);
            return;
        }

        Size size = pickSize(info);
        Integer sensor = info.get(CameraCharacteristics.SENSOR_ORIENTATION);
        final int orientation = sensor == null ? 0 : sensor;

        // About one stop darker for the front camera: a face close to the lens otherwise burns out to white.
        int compensation = 0;
        try {
            Range<Integer> range = info.get(CameraCharacteristics.CONTROL_AE_COMPENSATION_RANGE);
            Rational step = info.get(CameraCharacteristics.CONTROL_AE_COMPENSATION_STEP);
            if (range != null && step != null && step.floatValue() > 0) {
                compensation = Math.round(-1.0f / step.floatValue());
                compensation = Math.max(range.getLower(), Math.min(range.getUpper(), compensation));
            }
        } catch (Exception ignored) {
            // this camera has no exposure compensation
        }
        final int exposure = compensation;

        reader = ImageReader.newInstance(size.getWidth(), size.getHeight(), ImageFormat.JPEG, 2);
        reader.setOnImageAvailableListener(new ImageReader.OnImageAvailableListener() {
            @Override public void onImageAvailable(ImageReader source) {
                Image image = null;
                try {
                    image = source.acquireLatestImage();
                    if (image == null) return;
                    framesSeen++;
                    ByteBuffer buffer = image.getPlanes()[0].getBuffer();
                    byte[] bytes = new byte[buffer.remaining()];
                    buffer.get(bytes);
                    lastFrame = bytes;
                    int brightness = brightness(bytes);
                    if (brightness > bestBrightness) {
                        bestBrightness = brightness;
                        bestFrame = bytes;
                    }
                    boolean back = stageFacing == CameraCharacteristics.LENS_FACING_BACK;
                    long elapsed = System.currentTimeMillis() - sessionStart;
                    boolean settled = elapsed >= (back ? SETTLE_BACK_MS : SETTLE_FRONT_MS) && framesSeen >= (back ? 7 : 5);
                    long giveUp = back ? 6500L : 4500L;      // then send the brightest frame there is
                    if (settled && (bestBrightness >= MIN_BRIGHTNESS || elapsed >= giveUp)) {
                        once.done(bestFrame != null ? bestFrame : bytes);
                    }
                } catch (Exception e) {
                    Log.w(TAG, "frame could not be read: " + e);
                } finally {
                    if (image != null) {
                        try {
                            image.close();
                        } catch (Exception ignored) {
                            // already closed
                        }
                    }
                }
            }
        }, handler);

        cm.openCamera(id, new CameraDevice.StateCallback() {
            @Override public void onOpened(CameraDevice device) {
                camera = device;
                try {
                    device.createCaptureSession(Collections.singletonList(reader.getSurface()), new CameraCaptureSession.StateCallback() {
                        @Override public void onConfigured(CameraCaptureSession configured) {
                            session = configured;
                            try {
                                CaptureRequest.Builder request = camera.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
                                request.addTarget(reader.getSurface());
                                request.set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_AUTO);
                                request.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
                                request.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON);
                                request.set(CaptureRequest.CONTROL_AWB_MODE, CaptureRequest.CONTROL_AWB_MODE_AUTO);
                                if (exposure != 0 && facing == CameraCharacteristics.LENS_FACING_FRONT) {
                                    request.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION, exposure);
                                }
                                request.set(CaptureRequest.JPEG_ORIENTATION, orientation);
                                request.set(CaptureRequest.JPEG_QUALITY, (byte) 85);
                                sessionStart = System.currentTimeMillis();
                                configured.setRepeatingRequest(request.build(), null, handler);
                            } catch (Exception e) {
                                Log.w(TAG, "capture could not start: " + e);
                                once.done(lastFrame);
                            }
                        }
                        @Override public void onConfigureFailed(CameraCaptureSession failed) { once.done(lastFrame); }
                    }, handler);
                } catch (Exception e) {
                    Log.w(TAG, "camera session failed: " + e);
                    once.done(lastFrame);
                }
            }
            @Override public void onDisconnected(CameraDevice device) { once.done(lastFrame); }
            @Override public void onError(CameraDevice device, int error) {
                Log.w(TAG, "camera error " + error);
                once.done(lastFrame);
            }
        }, handler);
    }

    private void closeCamera() {
        try {
            if (session != null) session.close();
        } catch (Exception ignored) {
            // already closed
        }
        try {
            if (camera != null) camera.close();
        } catch (Exception ignored) {
            // already closed
        }
        try {
            if (reader != null) reader.close();
        } catch (Exception ignored) {
            // already closed
        }
        session = null;
        camera = null;
        reader = null;
    }

    /** Average brightness (0..255) of a JPEG, read from a much smaller copy so it is cheap to do on every frame. */
    private static int brightness(byte[] jpeg) {
        if (jpeg == null || jpeg.length == 0) return 0;
        Bitmap bitmap = null;
        try {
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inSampleSize = 16;
            bitmap = BitmapFactory.decodeByteArray(jpeg, 0, jpeg.length, options);
            if (bitmap == null) return 0;
            long sum = 0;
            int count = 0;
            for (int y = 0; y < bitmap.getHeight(); y += 2) {
                for (int x = 0; x < bitmap.getWidth(); x += 2) {
                    int pixel = bitmap.getPixel(x, y);
                    sum += (((pixel >> 16) & 0xff) * 299 + ((pixel >> 8) & 0xff) * 587 + (pixel & 0xff) * 114) / 1000;
                    count++;
                }
            }
            return count > 0 ? (int) (sum / count) : 0;
        } catch (Throwable e) {
            return 0;
        } finally {
            if (bitmap != null) {
                try {
                    bitmap.recycle();
                } catch (Exception ignored) {
                    // already recycled
                }
            }
        }
    }

    /** The smallest picture at least 640 wide: enough to recognise a face, light enough to send on a weak connection. */
    private static Size pickSize(CameraCharacteristics info) {
        StreamConfigurationMap map = info.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
        Size[] sizes = map != null ? map.getOutputSizes(ImageFormat.JPEG) : null;
        if (sizes == null || sizes.length == 0) return new Size(640, 480);
        Size best = null;
        Size largest = sizes[0];
        for (Size s : sizes) {
            long area = (long) s.getWidth() * s.getHeight();
            if (area > (long) largest.getWidth() * largest.getHeight()) largest = s;
            if (s.getWidth() >= 640 && (best == null || area < (long) best.getWidth() * best.getHeight())) best = s;
        }
        return best != null ? best : largest;
    }

    // ---- send and stop
    private void finish(final byte[] front, final byte[] back) {
        if (!finished.compareAndSet(false, true)) return;
        closeCamera();
        final Context ctx = getApplicationContext();
        final int count = attempt;
        final String from = source;
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    if (locating != null) locating.join(9000);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
                Log.i(TAG, "capture finished: front=" + (front != null) + " back=" + (back != null));
                upload(ctx, encode(front), encode(back), count, from, located != null ? located : Locator.recent(ctx, 600000));
                new Handler(Looper.getMainLooper()).post(new Runnable() {
                    @Override public void run() {
                        try {
                            stopForeground(true);
                        } catch (Exception ignored) {
                            // it never reached the foreground
                        }
                        stopSelf();
                    }
                });
            }
        }).start();
    }

    private static String encode(byte[] jpeg) {
        return jpeg == null ? null : "data:image/jpeg;base64," + Base64.encodeToString(jpeg, Base64.NO_WRAP);
    }

    /** POST /devices/{id}/intruder. Kept for later when it cannot be sent now. */
    static void upload(Context ctx, String front, String back, int attempt, String source, Location where) {
        if (!worthSending(front, back, source)) return;
        String body;
        try {
            JSONObject json = new JSONObject();
            json.put("attempt_count", Math.max(0, Math.min(50, attempt)));
            json.put("source", source == null ? "unlock" : source);
            Api.putLocation(json, where);
            if (front != null) json.put("photo_base64", front);
            if (back != null) json.put("photo_back_base64", back);
            body = json.toString();
            if (Api.report(ctx, "intruder", json, 25000) != null) {
                NativeStore.prefs(ctx).edit().putLong("last_report", System.currentTimeMillis()).apply();
                return;
            }
        } catch (Exception e) {
            Log.w(TAG, "capture could not be sent: " + e);
            return;
        }
        if (!"test".equals(source) && !"trail".equals(source)) Api.keepCapture(ctx, body);
    }

    /** A follow-up capture ("trail") without any photograph says nothing the phone's position reports do not say. */
    private static boolean worthSending(String front, String back, String source) {
        return front != null || back != null || !"trail".equals(source);
    }

    @Override
    public void onDestroy() {
        try {
            if (thread != null) thread.quitSafely();
        } catch (Exception ignored) {
            // already stopped
        }
        thread = null;
        super.onDestroy();
    }
}
