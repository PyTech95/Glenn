package pt.glenntek.app;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.lang.ref.WeakReference;

/**
 * The "lost phone" screen: shown over the lock screen while the siren sounds, with the owner's message
 * and the number to call. Whoever finds the phone can read it without unlocking anything.
 *
 * "Stop siren" asks for the phone's own unlock code first, even when the phone is already unlocked,
 * so that only its owner can silence it.
 */
public class SirenActivity extends Activity {
    private static final int CONFIRM_OWNER = 41;
    private static WeakReference<SirenActivity> showing = new WeakReference<>(null);

    static void open(Context ctx, boolean ask) {
        try {
            Intent intent = new Intent(ctx, SirenActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            if (ask) intent.putExtra("ask", true);
            ctx.startActivity(intent);
        } catch (Exception ignored) {
            // Android shows it from the notification instead
        }
    }

    static void close() {
        final SirenActivity activity = showing.get();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override public void run() {
                try {
                    activity.finish();
                } catch (Exception ignored) {
                    // already closed
                }
            }
        });
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        }
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (!SirenController.isActive()) {
            finish();
            return;
        }
        showing = new WeakReference<>(this);
        setContentView(build());
        if (getIntent() != null && getIntent().getBooleanExtra("ask", false)) stopPressed();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (intent != null && intent.getBooleanExtra("ask", false)) stopPressed();
    }

    private String text(String portuguese, String english) { return NativeStore.text(this, portuguese, english); }

    private int dp(int value) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value, getResources().getDisplayMetrics()));
    }

    private TextView label(String words, int sp, boolean bold) {
        TextView view = new TextView(this);
        view.setText(words);
        view.setTextColor(Color.WHITE);
        view.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        view.setGravity(Gravity.CENTER_HORIZONTAL);
        if (bold) view.setTypeface(Typeface.DEFAULT_BOLD);
        return view;
    }

    private LinearLayout.LayoutParams below(int gapDp) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        params.topMargin = dp(gapDp);
        return params;
    }

    private View build() {
        SharedPreferences sp = NativeStore.prefs(this);
        String message = sp.getString("lost_message", "");
        String phone = sp.getString("contact_phone", "");

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setBackgroundColor(Color.parseColor("#C2352B"));
        box.setPadding(dp(28), dp(84), dp(28), dp(64));

        box.addView(label(text("Telemóvel perdido", "Lost phone"), 30, true), below(0));
        box.addView(label(!message.isEmpty() ? message
                : text("Este telemóvel foi dado como perdido pelo dono.", "This phone was reported lost by its owner."), 20, false), below(18));
        if (!phone.isEmpty()) {
            box.addView(label(text("Se o encontrou, ligue para", "If you found it, please call"), 17, false), below(30));
            box.addView(label(phone, 30, true), below(6));
        }

        View space = new View(this);
        box.addView(space, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        if (SirenController.stoppable()) {
            Button stop = new Button(this);
            stop.setText(text("Parar sirene", "Stop siren"));
            stop.setAllCaps(false);
            stop.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
            stop.setTypeface(Typeface.DEFAULT_BOLD);
            stop.setTextColor(Color.parseColor("#C2352B"));
            GradientDrawable shape = new GradientDrawable();
            shape.setColor(Color.WHITE);
            shape.setCornerRadius(dp(16));
            stop.setBackground(shape);
            stop.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View view) { stopPressed(); }
            });
            box.addView(stop, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(56)));
            box.addView(label(text("Pede o código de desbloqueio deste telemóvel.", "It asks for this phone's unlock code."), 14, false), below(10));
        }
        return box;
    }

    /** Stops the siren once the person has shown that they know the phone's unlock code. */
    private void stopPressed() {
        if (!SirenController.isActive() || !SirenController.stoppable()) return;
        KeyguardManager keyguard = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        boolean secure = keyguard != null && keyguard.isDeviceSecure();
        if (!secure) {                                   // a phone with no PIN at all: there is nothing to ask for
            SirenController.stop(this, true);
            return;
        }
        if (keyguard.isDeviceLocked()) {
            // Unlocking is the proof. SirenService hears the unlock and stops the siren.
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                keyguard.requestDismissKeyguard(this, null);
            } else {
                Toast.makeText(this, text("Desbloqueie o telemóvel para parar a sirene.", "Unlock the phone to stop the siren."), Toast.LENGTH_LONG).show();
            }
            return;
        }
        try {
            Intent confirm = keyguard.createConfirmDeviceCredentialIntent(
                    text("Parar sirene", "Stop siren"), text("Confirme o código deste telemóvel.", "Confirm this phone's code."));
            if (confirm != null) {
                startActivityForResult(confirm, CONFIRM_OWNER);
                return;
            }
        } catch (Exception ignored) {
            // this phone cannot ask again: an unlocked phone is then taken as its owner's
        }
        SirenController.stop(this, true);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == CONFIRM_OWNER && resultCode == RESULT_OK) SirenController.stop(this, true);
    }

    @Override
    public void onBackPressed() {
        if (!SirenController.isActive()) super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        if (showing.get() == this) showing = new WeakReference<>(null);
        super.onDestroy();
    }
}
