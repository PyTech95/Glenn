package pt.glenntek.app;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;

/**
 * The siren's sound: a wail between about 600 and 1300 Hz, made in code (no sound file) and played as an
 * ALARM, so it is heard with the phone on silent or vibrate. While it plays, the alarm volume is put back
 * to the maximum every second and a half, so the volume keys cannot hush it.
 */
public final class SirenPlayer {
    private static final int SAMPLE_RATE = 44100;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static AudioTrack track;
    private static Vibrator vibrator;
    private static Runnable volumeGuard;
    private static int volumeBefore = -1;
    private static Context lastContext;        // the app itself, kept so the alarm volume can be put back afterwards

    private SirenPlayer() {}

    public static synchronized boolean playing() { return track != null; }

    public static synchronized void start(Context context) {
        stop();
        final Context ctx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        lastContext = ctx;
        loud(ctx);
        vibrate(ctx);
        try {
            byte[] pcm = wail();                 // two seconds, repeated for ever
            int frames = pcm.length / 2;         // 16-bit mono
            AudioAttributes attributes = new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ALARM)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build();
            AudioFormat format = new AudioFormat.Builder()
                    .setSampleRate(SAMPLE_RATE)
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build();
            track = new AudioTrack(attributes, format, pcm.length, AudioTrack.MODE_STATIC, AudioManager.AUDIO_SESSION_ID_GENERATE);
            track.write(pcm, 0, pcm.length);
            track.setLoopPoints(0, frames, -1);
            track.setVolume(AudioTrack.getMaxVolume());
            track.play();
        } catch (Exception e) {
            try {
                if (track != null) track.release();
            } catch (Exception ignored) {
                // nothing to release
            }
            track = null;
        }
        volumeGuard = new Runnable() {
            @Override public void run() {
                synchronized (SirenPlayer.class) {
                    if (track == null) return;
                    loud(ctx);
                    MAIN.postDelayed(this, 1500);
                }
            }
        };
        MAIN.postDelayed(volumeGuard, 1500);
    }

    private static byte[] wail() {
        int n = SAMPLE_RATE * 2;
        byte[] out = new byte[n * 2];
        double phase = 0;
        for (int i = 0; i < n; i++) {
            double t = (double) i / SAMPLE_RATE;
            double hz = 950 + 350 * Math.sin(2 * Math.PI * 2.0 * t);
            phase += 2 * Math.PI * hz / SAMPLE_RATE;
            short sample = (short) (Math.sin(phase) * 31000);
            out[i * 2] = (byte) (sample & 0xff);
            out[i * 2 + 1] = (byte) ((sample >> 8) & 0xff);
        }
        return out;
    }

    private static void loud(Context ctx) {
        try {
            AudioManager am = (AudioManager) ctx.getSystemService(Context.AUDIO_SERVICE);
            if (am == null) return;
            int now = am.getStreamVolume(AudioManager.STREAM_ALARM);
            if (volumeBefore < 0) volumeBefore = now;
            int max = am.getStreamMaxVolume(AudioManager.STREAM_ALARM);
            if (now < max) am.setStreamVolume(AudioManager.STREAM_ALARM, max, 0);
        } catch (Exception ignored) {
            // some phones do not let an app touch the volume: the siren still plays at the volume set
        }
    }

    private static void vibrate(Context ctx) {
        try {
            vibrator = (Vibrator) ctx.getSystemService(Context.VIBRATOR_SERVICE);
            if (vibrator == null || !vibrator.hasVibrator()) return;
            long[] pattern = {0, 700, 400};
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) vibrator.vibrate(VibrationEffect.createWaveform(pattern, 0));
            else vibrator.vibrate(pattern, 0);
        } catch (Exception e) {
            vibrator = null;
        }
    }

    public static synchronized void stop() {
        if (volumeGuard != null) {
            MAIN.removeCallbacks(volumeGuard);
            volumeGuard = null;
        }
        boolean was = track != null;
        try {
            if (track != null) {
                track.stop();
                track.release();
            }
        } catch (Exception ignored) {
            // already stopped
        }
        track = null;
        try {
            if (vibrator != null) vibrator.cancel();
        } catch (Exception ignored) {
            // already stopped
        }
        vibrator = null;
        if (was && volumeBefore >= 0 && lastContext != null) {
            try {
                AudioManager am = (AudioManager) lastContext.getSystemService(Context.AUDIO_SERVICE);
                if (am != null) am.setStreamVolume(AudioManager.STREAM_ALARM, volumeBefore, 0);
            } catch (Exception ignored) {
                // the volume stays where it is
            }
        }
        volumeBefore = -1;
    }

}
