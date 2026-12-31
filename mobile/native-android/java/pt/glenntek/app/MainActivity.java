package pt.glenntek.app;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

/** The app's only screen: the web part of the app, plus the bridge to the phone (GlenntekNativePlugin). */
public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(GlenntekNativePlugin.class);
        super.onCreate(savedInstanceState);
        Channels.ensure(this);
        ShutdownWatch.ensure(this);
    }

    @Override
    public void onResume() {
        super.onResume();
        // Send what could not be sent while the phone was offline.
        new Thread(new Runnable() {
            @Override public void run() {
                try {
                    Api.flushPending(getApplicationContext());
                } catch (Exception ignored) {
                    // tried again at the next check-in
                }
            }
        }).start();
    }
}
