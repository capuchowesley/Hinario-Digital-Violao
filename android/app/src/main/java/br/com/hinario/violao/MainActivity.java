package br.com.hinario.violao;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.window.OnBackInvokedDispatcher;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import java.io.IOException;
import java.io.OutputStream;

/**
 * Casca fina em volta do app web. Tudo roda offline a partir de assets/www,
 * servido em https://appassets.androidplatform.net (origem segura: fetch, MediaRecorder,
 * Web Audio e localStorage funcionam como em um site).
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String HOME = "https://" + HOST + "/assets/www/index.html";

    private WebView web;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().setStatusBarColor(Color.parseColor("#07080B"));
        getWindow().setNavigationBarColor(Color.parseColor("#07080B"));

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#07080B"));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);

        // Android 15+ desenha o app por baixo das barras do sistema (edge-to-edge) quando targetSdk >= 35.
        // O contêiner aplica as margens das barras, do recorte da câmera e do teclado.
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#07080B"));
        root.addView(web, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            }
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                    insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets.consumeSystemWindowInsets();
        });
        setContentView(root);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);              // preferências e último hino
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setTextZoom(100);                        // layout não muda com o tamanho da fonte do sistema
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .setDomain(HOST)
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return loader.shouldInterceptRequest(r.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (HOST.equals(u.getHost())) return false;
                if ("https".equals(u.getScheme())) {   // links externos abrem no navegador
                    try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                request.deny();                          // não precisa de câmera/microfone
            }
        });

        web.addJavascriptInterface(new Bridge(), "AndroidBridge");

        // Android 13+: Voltar previsto (targetSdk 36 não chama mais onBackPressed)
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }

        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(HOME);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onPause() {
        web.onPause();       // dispara visibilitychange: o app pausa a música e a gravação
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    /** 1º fecha a lista/janela aberta, 2º volta no histórico, 3º sai do app. */
    private void handleBack() {
        web.evaluateJavascript("(function(){var s=document.querySelector('.sheet:not([hidden])');"
                + "if(s){var b=s.querySelector('.x');if(b){b.click();return 1;}}return 0;})()",
                value -> {
                    if (!"1".equals(value)) {
                        if (web.canGoBack()) web.goBack();
                        else finish();
                    }
                });
    }

    // Android 12 e anterior (e 13+ sem o callback): botão Voltar clássico
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        handleBack();
    }

    @Override
    protected void onDestroy() {
        if (web != null) { web.removeJavascriptInterface("AndroidBridge"); web.destroy(); }
        super.onDestroy();
    }

    /** Ponte JS -> Android: salva o vídeo gravado em Filmes/Hinario Violao (galeria). */
    public class Bridge {
        private Uri uri;
        private OutputStream os;

        @JavascriptInterface
        public synchronized String beginSave(String name, String mime) {
            try {
                abortSave();
                String safe = name.replaceAll("[^\\p{L}\\p{N}._-]", "_");
                if (safe.isEmpty()) safe = "hino-violao.mp4";
                String type = (mime != null && mime.startsWith("video/")) ? mime : "video/mp4";
                ContentValues v = new ContentValues();
                v.put(MediaStore.Video.Media.DISPLAY_NAME, safe);
                v.put(MediaStore.Video.Media.MIME_TYPE, type);
                v.put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/Hinario Violao");
                v.put(MediaStore.Video.Media.IS_PENDING, 1);
                ContentResolver cr = getContentResolver();
                uri = cr.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, v);
                if (uri == null) return "err";
                os = cr.openOutputStream(uri);
                return os == null ? "err" : "ok";
            } catch (Exception e) {
                abortSave();
                return "err";
            }
        }

        @JavascriptInterface
        public synchronized String appendSave(String base64) {
            if (os == null) return "err";
            try {
                os.write(Base64.decode(base64, Base64.DEFAULT));
                return "ok";
            } catch (Exception e) {
                abortSave();
                return "err";
            }
        }

        @JavascriptInterface
        public synchronized String endSave() {
            if (os == null || uri == null) return "err";
            try {
                os.close();
                os = null;
                ContentValues v = new ContentValues();
                v.put(MediaStore.Video.Media.IS_PENDING, 0);
                getContentResolver().update(uri, v, null, null);
                uri = null;
                return "ok";
            } catch (Exception e) {
                abortSave();
                return "err";
            }
        }

        @JavascriptInterface
        public synchronized void abortSave() {
            try { if (os != null) os.close(); } catch (IOException ignored) { }
            try { if (uri != null) getContentResolver().delete(uri, null, null); } catch (Exception ignored) { }
            os = null;
            uri = null;
        }
    }
}
