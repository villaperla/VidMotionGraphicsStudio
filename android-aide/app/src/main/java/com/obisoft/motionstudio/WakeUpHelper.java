package com.obisoft.motionstudio;

import java.net.HttpURLConnection;
import java.net.URL;

/** Comprueba si el servidor (Render) ya está despierto: GET con timeout corto. */
public class WakeUpHelper {
    public static boolean isUp(String url, int timeoutMs) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(timeoutMs);
            c.setReadTimeout(timeoutMs);
            c.setRequestMethod("GET");
            c.setInstanceFollowRedirects(true);
            int code = c.getResponseCode();
            return code >= 200 && code < 400;
        } catch (Exception e) {
            return false;
        } finally {
            if (c != null) c.disconnect();
        }
    }
}
