package id.cekjakarta;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.GeolocationPermissions;
import android.webkit.SslErrorHandler;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Cek Jakarta dalam satu layar web. Alamat servernya ada di res/values/strings.xml. */
public class MainActivity extends Activity {
    private WebView web;
    private String alamat;
    private String asalMintaLokasi;
    private GeolocationPermissions.Callback jawabLokasi;

    @Override
    protected void onCreate(Bundle simpanan) {
        super.onCreate(simpanan);
        alamat = getString(R.string.alamat);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest minta) {
                Uri u = minta.getUrl();
                if (Uri.parse(alamat).getHost().equals(u.getHost())) return false;
                if ("cobalagi".equals(u.getScheme())) {
                    v.loadUrl(alamat);
                    return true;
                }
                // Tautan ke situs lain (sumber data, artikel) dibuka di browser HP.
                if ("https".equals(u.getScheme()) || "http".equals(u.getScheme())) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, u));
                    } catch (ActivityNotFoundException e) {
                        return true;
                    }
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest minta, WebResourceError salah) {
                if (minta.isForMainFrame()) belumTersambung(v);
            }

            @Override
            public void onReceivedHttpError(WebView v, WebResourceRequest minta, WebResourceResponse jawab) {
                if (minta.isForMainFrame()) belumTersambung(v);
            }

            @Override
            public void onReceivedSslError(WebView v, SslErrorHandler penangan, SslError salah) {
                penangan.cancel();   // sertifikat yang tidak dikenal tidak pernah diterima
                if (salah.getUrl().equals(alamat)) belumTersambung(v);
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String asal, GeolocationPermissions.Callback jawab) {
                if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
                    jawab.invoke(asal, true, false);
                    return;
                }
                asalMintaLokasi = asal;
                jawabLokasi = jawab;
                requestPermissions(new String[] {Manifest.permission.ACCESS_FINE_LOCATION,
                        Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
            }
        });

        // Jalur Wi-Fi di PC hanya meneruskan permintaan yang membawa kunci ini.
        CookieManager.getInstance().setCookie(alamat,
                "kunci=" + getString(R.string.kunci) + "; Path=/; Max-Age=31536000; Secure; HttpOnly; SameSite=Strict");

        if (simpanan == null || web.restoreState(simpanan) == null) web.loadUrl(alamat);
    }

    private void belumTersambung(WebView v) {
        v.loadDataWithBaseURL(null, "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                + "<div style='font-family:sans-serif;text-align:center;padding:25vh 24px'>"
                + "<h2>Belum tersambung</h2><p>Sambungkan HP ke Wi-Fi yang sama dengan komputer, dan pastikan "
                + "Cek Jakarta serta Jalur Wi-Fi di komputer sedang jalan.</p><p><a href='cobalagi://ya' style='display:inline-block;"
                + "padding:12px 24px;background:#0b6e99;color:#fff;border-radius:8px;"
                + "text-decoration:none'>Coba lagi</a></p></div>", "text/html", "utf-8", null);
    }

    @Override
    public void onRequestPermissionsResult(int kode, String[] izin, int[] hasil) {
        if (jawabLokasi == null) return;
        boolean boleh = false;
        for (int h : hasil) boleh |= h == PackageManager.PERMISSION_GRANTED;
        jawabLokasi.invoke(asalMintaLokasi, boleh, false);
        jawabLokasi = null;
    }

    @Override
    protected void onSaveInstanceState(Bundle simpanan) {
        super.onSaveInstanceState(simpanan);
        web.saveState(simpanan);
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();   // bus dan CCTV tidak diminta selagi aplikasi tidak dilihat
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
}
