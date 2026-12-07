// AIDE: wrapper WebView del Motion Graphics Studio.
// La URL se cambia SOLO en assets/config.json y en res/values/strings.xml (studio_url).
// Si la URL es de Render gratis, la pantalla de inicio (SplashActivity) muestra
// el logo y "Despertando el servidor…" y reintenta hasta que Render responde HTTP 200.
package com.obisoft.motionstudio;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.ImageView;
import android.widget.ProgressBar;
import android.widget.TextView;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.Executors;
import org.json.JSONObject;

public class SplashActivity extends Activity {
    private TextView statusText;
    private long startMs;
    private volatile boolean done = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_splash);
        statusText = findViewById(R.id.statusText);
        startMs = System.currentTimeMillis();
        // El logo está en res/drawable/logo.png
        ImageView logo = findViewById(R.id.logoView);
        logo.setImageResource(R.drawable.logo);
        checkServer();
    }

    private String studioUrl() {
        // 1) assets/config.json manda; 2) si falla, strings.xml (studio_url)
        try {
            InputStream is = getAssets().open("config.json");
            byte[] buf = new byte[is.available()];
            is.read(buf);
            is.close();
            String url = new JSONObject(new String(buf, StandardCharsets.UTF_8))
                    .optString("studio_url", "");
            if (!url.isEmpty()) return url;
        } catch (Exception ignored) {}
        return getString(R.string.studio_url);
    }

    private void checkServer() {
        final String url = studioUrl();
        final Handler ui = new Handler(Looper.getMainLooper());
        Executors.newSingleThreadExecutor().execute(() -> {
            int attempt = 0;
            while (!done && attempt < 60) { // hasta ~5 minutos (60 x 5 s)
                attempt++;
                final int a = attempt;
                final long secs = (System.currentTimeMillis() - startMs) / 1000;
                ui.post(() -> statusText.setText(
                        "Despertando el servidor…\nIntento " + a + " • " + secs + " s\n" + url));
                if (WakeUpHelper.isUp(url, 10000)) {
                    done = true;
                    ui.post(() -> {
                        Intent i = new Intent(SplashActivity.this, MainActivity.class);
                        i.putExtra("url", url);
                        startActivity(i);
                        finish();
                    });
                    return;
                }
                try { Thread.sleep(5000); } catch (InterruptedException e) { return; }
            }
            if (!done) {
                ui.post(() -> {
                    statusText.setText("No se pudo despertar el servidor.\nRevisa tu conexión y la URL en config.json.\n\n" + url);
                    findViewById(R.id.retryBtn).setVisibility(View.VISIBLE);
                    findViewById(R.id.retryBtn).setOnClickListener(v -> {
                        findViewById(R.id.retryBtn).setVisibility(View.GONE);
                        startMs = System.currentTimeMillis();
                        checkServer();
                    });
                });
            }
        });
    }
}
