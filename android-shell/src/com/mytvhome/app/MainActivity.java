package com.mytvhome.app;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.HashMap;

/**
 * Framework-only WebView host for the my-tv-home web UI.
 *
 * The UI is served from the APK's assets over a virtual https://tv.home origin
 * (via shouldInterceptRequest) instead of file://. A real secure origin avoids
 * the WebView's file:// sub-resource and cross-origin restrictions, so CSS/JS,
 * fonts, images and the weather fetch all work. A bridge lets the dock launch
 * installed apps. Debug lines go to a pullable file (this TV disables logcat).
 */
public class MainActivity extends Activity {

    private WebView web;
    private volatile boolean overlayOpen = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        File log = new File(getExternalFilesDir(null), "debug.log");
        log.delete();
        dlog("onCreate");
        goImmersive();

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setBackgroundColor(0xFF05070A);
        web.addJavascriptInterface(new Bridge(), "TVHome");
        web.setWebViewClient(new AssetClient());
        setContentView(web);
        web.loadUrl("https://tv.home/index.html");
    }

    private void goImmersive() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) goImmersive();
    }

    @Override
    public void onBackPressed() {
        if (web != null && overlayOpen) {
            web.evaluateJavascript("window.__closeOverlay && window.__closeOverlay()", null);
        } else {
            finish();
        }
    }

    /** Select/OK is dropped by the WebView when no DOM element is natively focused, so
        forward it (and Enter / the remote's A button) to the UI explicitly. */
    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_DPAD_CENTER
                || keyCode == KeyEvent.KEYCODE_ENTER
                || keyCode == KeyEvent.KEYCODE_BUTTON_A) {
            if (web != null) {
                web.evaluateJavascript("window.__select && window.__select()", null);
                return true;
            }
        }
        return super.onKeyDown(keyCode, event);
    }

    void dlog(String m) {
        try {
            FileOutputStream o = new FileOutputStream(new File(getExternalFilesDir(null), "debug.log"), true);
            o.write((m + "\n").getBytes("UTF-8"));
            o.close();
        } catch (Exception ignored) {
        }
    }

    static String mime(String p) {
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".js")) return "application/javascript";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".jpg") || p.endsWith(".jpeg")) return "image/jpeg";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".svg")) return "image/svg+xml";
        return "application/octet-stream";
    }

    static boolean isText(String m) {
        return m.startsWith("text/") || m.equals("application/javascript")
                || m.equals("application/json") || m.equals("image/svg+xml");
    }

    class AssetClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
            Uri u = req.getUrl();
            if (u != null && "tv.home".equals(u.getHost())) {
                String path = u.getPath();
                if (path == null || path.equals("/")) path = "/index.html";
                String asset = path.substring(1);
                String m = mime(asset);
                try {
                    InputStream is = getAssets().open(asset);
                    dlog("SERVE " + asset);
                    return new WebResourceResponse(m, isText(m) ? "utf-8" : null, is);
                } catch (Exception e) {
                    dlog("MISS " + asset + " : " + e);
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found",
                            new HashMap<String, String>(), null);
                }
            }
            return super.shouldInterceptRequest(v, req);
        }
    }

    class Bridge {
        @JavascriptInterface
        public void launchApp(String pkg) {
            try {
                PackageManager pm = getPackageManager();
                Intent i = pm.getLeanbackLaunchIntentForPackage(pkg);
                if (i == null) i = pm.getLaunchIntentForPackage(pkg);
                if (i != null) {
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(i);
                }
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public void setOverlayOpen(boolean open) {
            overlayOpen = open;
        }

        @JavascriptInterface
        public void log(String msg) {
            dlog("JS " + msg);
        }
    }
}
