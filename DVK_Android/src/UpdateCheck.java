package org.ppml.dvk;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashSet;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Only the native activity can request release metadata. The WebView stays offline. */
final class UpdateCheck {
    static final String RELEASES = "https://github.com/Shaochen4real/DVK_GUI/releases";
    private static final String API = "https://api.github.com/repos/Shaochen4real/DVK_GUI/releases/latest";
    private static final String VERSION = "[0-9]+\\.[0-9]+\\.[0-9]+";
    final String title, message, download, availableVersion;

    UpdateCheck(String title, String message, String download, String availableVersion) {
        this.title = title;
        this.message = message;
        this.download = download;
        this.availableVersion = availableVersion;
    }

    boolean shouldShow(boolean manual, String ignoredVersion) {
        return manual || (availableVersion != null && !availableVersion.equals(ignoredVersion));
    }

    static UpdateCheck fetch(String installed) throws IOException, JSONException {
        HttpURLConnection conn = (HttpURLConnection) new URL(API).openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setConnectTimeout(10000);
        conn.setReadTimeout(10000);
        conn.setRequestProperty("User-Agent", "DVK-GUI-Android");
        conn.setRequestProperty("Accept", "application/vnd.github+json");
        try {
            if (conn.getResponseCode() != 200) throw new IOException("Release unavailable");
            ByteArrayOutputStream data = new ByteArrayOutputStream();
            try (InputStream in = conn.getInputStream()) {
                byte[] buffer = new byte[8192];
                int n;
                while ((n = in.read(buffer)) != -1) {
                    if (data.size() + n > 1024 * 1024) throw new IOException("Release too large");
                    data.write(buffer, 0, n);
                }
            }
            JSONObject release = new JSONObject(data.toString("UTF-8"));
            if (release.getBoolean("draft") || release.getBoolean("prerelease")) {
                throw new IOException("Expected a stable release");
            }
            Set<String> uploaded = new HashSet<>();
            JSONArray assets = release.optJSONArray("assets");
            if (assets != null) {
                for (int i = 0; i < assets.length(); i++) {
                    JSONObject asset = assets.optJSONObject(i);
                    if (asset != null && "uploaded".equals(asset.optString("state"))) {
                        uploaded.add(asset.optString("name"));
                    }
                }
            }
            String notes = release.opt("body") instanceof String ? release.getString("body") : "";
            return compare(installed, release.getString("tag_name"), notes, uploaded);
        } finally {
            conn.disconnect();
        }
    }

    static UpdateCheck compare(String installed, String tag, String body, Set<String> uploaded) {
        if (!tag.matches("[vV]?" + VERSION) || !installed.matches(VERSION + "(-[A-Za-z0-9.-]+)?")) {
            throw new IllegalArgumentException("Invalid version");
        }
        String version = tag.replaceFirst("^[vV]", "");
        String[] latest = version.split("\\.");
        String[] current = installed.split("-", 2)[0].split("\\.");
        int order = 0;
        for (int i = 0; i < 3 && order == 0; i++) {
            order = Integer.compare(Integer.parseInt(latest[i]), Integer.parseInt(current[i]));
        }
        if (order < 0 || (order == 0 && !installed.contains("-"))) {
            return new UpdateCheck("DVK GUI " + installed, order < 0
                    ? "This build is newer than the latest stable release (" + version + ")."
                    : "You have the latest stable release.", null, null);
        }

        // Display plain text, omitting the cross-platform downloads table.
        String notes = body.split("(?im)^#{1,6} +(downloads?|choose your download)\\s*$", 2)[0]
                .replaceFirst("(?im)^#{1,6} +what['’]s new[^\\n]*", "")
                .replaceAll("\\[([^\\]\\n]+)\\]\\([^)]+\\)", "$1")
                .replace("**", "").replaceAll("(?m)^[-*] ", "• ").trim();
        if (notes.isEmpty()) notes = "No release notes were provided.";
        String name = "DVK_GUI_" + version + "_Android.apk";
        String download = null;
        if (uploaded.contains(name)) {
            download = RELEASES + "/download/" + tag + "/" + name;
        } else {
            notes += "\n\nNo Android APK was found for this release.";
        }
        return new UpdateCheck("DVK GUI " + version + " is available", notes, download, version);
    }
}
