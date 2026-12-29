package org.ppml.dvk;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.*;
import android.content.res.Configuration;
import android.graphics.Insets;
import android.net.Uri;
import android.os.*;
import android.util.Base64;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.util.Locale;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

public final class MainActivity extends Activity {
    private static final String HOME = "file:///android_asset/index.html";
    private static final int OPEN = 1, SAVE = 2;
    private WebView web;
    private ValueCallback<Uri[]> picker;
    private volatile File pending;
    private final Exporter exporter = new Exporter();
    private boolean checkingUpdates, manualCheck;
    private static final String IGNORED_VERSION = "ignoredVersion";

    // Keep app-owned dialogs in English. The external document picker uses the device locale.
    @Override protected void attachBaseContext(Context base) {
        Configuration config = new Configuration(base.getResources().getConfiguration());
        config.setLocale(Locale.ENGLISH);
        super.attachBaseContext(base.createConfigurationContext(config));
    }

    private void message(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (state != null && state.containsKey("export")) {
            File saved = new File(getCacheDir(), state.getString("export"));
            if (saved.isFile()) pending = saved;
        }
        FrameLayout frame = new FrameLayout(this);
        web = new WebView(this);
        frame.addView(web);
        setContentView(frame);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            frame.setOnApplyWindowInsetsListener((v, w) -> {
                Insets i = w.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
            frame.post(() -> getWindow().getInsetsController().setSystemBarsAppearance(
                    WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS |
                    WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                    WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS |
                    WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS));
            getWindow().setStatusBarColor(0xffffffff);
            getWindow().setNavigationBarColor(0xffffffff);
        }
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false); // Packaged android_asset resources remain available.
        s.setAllowContentAccess(true); // User-selected document URIs.
        s.setBlockNetworkLoads(true);
        s.setSupportZoom(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                return !HOME.equals(req.getUrl().toString());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb,
                                                       FileChooserParams params) {
                if (picker != null) picker.onReceiveValue(null);
                picker = cb;
                try {
                    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                            .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), OPEN);
                } catch (ActivityNotFoundException ex) {
                    picker = null;
                    cb.onReceiveValue(null);
                    message("No system file picker is available.");
                }
                return true;
            }
        });
        web.addJavascriptInterface(exporter, "Android");
        web.loadUrl(HOME);
        if (state == null) checkForUpdates(false);
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        File file = pending;
        if (file != null) state.putString("export", file.getName());
    }

    private void openBrowser(String url) {
        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); }
        catch (ActivityNotFoundException ex) { message("No browser is available."); }
    }

    private void checkForUpdates(boolean manual) {
        if (isFinishing() || isDestroyed()) return;
        // A manual request can reuse the in-flight startup check.
        if (manual) {
            manualCheck = true;
            message("Checking GitHub for updates…");
        }
        if (checkingUpdates) return;
        checkingUpdates = true;
        new Thread(() -> {
            UpdateCheck result;
            try {
                String installed = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
                result = UpdateCheck.fetch(installed);
            } catch (Exception ex) {
                result = new UpdateCheck("Could not check for updates",
                        "Try again later or view the releases on GitHub.", null, null);
            }
            UpdateCheck update = result;
            runOnUiThread(() -> showUpdate(update));
        }, "DVK update check").start();
    }

    private void showUpdate(UpdateCheck update) {
        checkingUpdates = false;
        boolean manual = manualCheck;
        manualCheck = false;
        if (isFinishing() || isDestroyed()) return;
        SharedPreferences prefs = getSharedPreferences("updates", MODE_PRIVATE);
        if (!update.shouldShow(manual, prefs.getString(IGNORED_VERSION, null))) return;
        AlertDialog.Builder dialog = new AlertDialog.Builder(this)
                .setTitle(update.title).setMessage(update.message)
                .setNeutralButton("GitHub", (d, which) -> openBrowser(UpdateCheck.RELEASES));
        if (!manual) {
            CheckBox remember = new CheckBox(this);
            remember.setText("Remember this choice for version " + update.availableVersion);
            remember.setChecked(false);
            int margin = Math.round(20 * getResources().getDisplayMetrics().density);
            FrameLayout options = new FrameLayout(this);
            options.setPadding(margin, 0, margin, 0);
            options.addView(remember, ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            dialog.setView(options);
            dialog.setNegativeButton("Ignore update", (d, which) -> {
                if (remember.isChecked()) {
                    prefs.edit().putString(IGNORED_VERSION, update.availableVersion).apply();
                }
            });
        } else {
            dialog.setNegativeButton("Close", null);
        }
        if (update.download != null) {
            dialog.setPositiveButton("Download APK", (d, which) -> openBrowser(update.download));
        }
        dialog.show();
    }

    // The WebView bridge runs on a worker thread. Stage bounded chunks in private
    // cache so a large project never crosses the bridge as one Base64 string.
    public final class Exporter {
        @JavascriptInterface public void openLink(String kind) {
            if ("updates".equals(kind)) runOnUiThread(() -> checkForUpdates(true));
            if ("guide".equals(kind)) runOnUiThread(() ->
                    openBrowser("https://github.com/Shaochen4real/DVK_GUI/tree/main/DVK_Android"));
        }

        private File staging;
        private ZipOutputStream zip;

        @JavascriptInterface public synchronized void cancelZip() {
            if (zip != null) {
                try { zip.close(); } catch (IOException ignored) {}
                zip = null;
            }
            if (staging != null) staging.delete();
            staging = null;
        }

        @JavascriptInterface public synchronized boolean zipPart(String path, String data,
                                                                  boolean first, boolean last) {
            if (pending != null || path.startsWith("/") || path.contains("\\")
                    || path.contains("../") || path.contains(":")) return false;
            try {
                if (zip == null) {
                    staging = File.createTempFile("dvk-", ".export", getCacheDir());
                    zip = new ZipOutputStream(new BufferedOutputStream(new FileOutputStream(staging)));
                    zip.setLevel(1);
                }
                if (first) zip.putNextEntry(new ZipEntry(path));
                zip.write(Base64.decode(data, Base64.DEFAULT));
                if (last) zip.closeEntry();
                return true;
            } catch (IOException | RuntimeException ex) {
                cancelZip();
                return false;
            }
        }

        @JavascriptInterface public synchronized boolean finishZip() {
            if (zip == null) return false;
            try {
                zip.close();
                zip = null;
                return save("DVK Figures.zip", "application/zip", "", true);
            } catch (IOException ex) {
                cancelZip();
                return false;
            }
        }

        @JavascriptInterface public synchronized boolean save(String name, String mime,
                                                               String data, boolean last) {
            if (pending != null || zip != null) return false;
            try {
                if (staging == null) staging = File.createTempFile("dvk-", ".export", getCacheDir());
                try (OutputStream out = new FileOutputStream(staging, true)) {
                    out.write(Base64.decode(data, Base64.DEFAULT));
                }
                if (last) {
                    pending = staging;
                    staging = null;
                    runOnUiThread(() -> {
                        try {
                            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT)
                                    .addCategory(Intent.CATEGORY_OPENABLE).setType(mime)
                                    .putExtra(Intent.EXTRA_TITLE, name), SAVE);
                        } catch (RuntimeException ex) {
                            if (pending != null) pending.delete();
                            pending = null;
                            message("Could not create the export file.");
                        }
                    });
                }
                return true;
            } catch (IOException | RuntimeException ex) {
                if (staging != null) staging.delete();
                staging = null;
                return false;
            }
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent intent) {
        super.onActivityResult(request, result, intent);
        Uri uri = result == RESULT_OK && intent != null ? intent.getData() : null;
        if (uri != null && !"content".equals(uri.getScheme())) uri = null;
        if (request == OPEN && picker != null) {
            picker.onReceiveValue(uri == null ? null : new Uri[]{uri});
            picker = null;
        } else if (request == SAVE) {
            File file = pending;
            pending = null;
            if (uri == null) { if (file != null) file.delete(); return; }
            if (file == null) { message("Export was interrupted. Please save again."); return; }
            final Uri destination = uri;
            new Thread(() -> {
                try {
                    try (InputStream in = new FileInputStream(file);
                         OutputStream out = getContentResolver().openOutputStream(destination, "wt")) {
                        if (out == null) throw new IOException();
                        byte[] buffer = new byte[65536];
                        int count;
                        while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
                    }
                    runOnUiThread(() -> message("File saved."));
                } catch (IOException | RuntimeException ex) {
                    runOnUiThread(() -> message("Could not write the file. Try another location."));
                } finally { file.delete(); }
            }).start();
        }
    }

    @Override protected void onDestroy() {
        exporter.cancelZip();
        if (picker != null) picker.onReceiveValue(null);
        ((ViewGroup) web.getParent()).removeView(web);
        web.destroy();
        super.onDestroy();
    }
}


