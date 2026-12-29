package org.ppml.dvk;

import java.util.Collections;
import java.util.Set;

/** Run with java -ea on the host JVM. No network or emulator required. */
public final class UpdateCheckTest {
    public static void main(String[] args) {
        String apk = "DVK_GUI_1.10.0_Android.apk";
        Set<String> assets = Collections.singleton(apk);
        String body = "## What's new in 1.10.0\r\n- **New plots**\r\n## Downloads\r\nOther packages";
        UpdateCheck update = UpdateCheck.compare("1.9.0", "v1.10.0", body, assets);
        assert update.message.equals("• New plots") : update.message;
        assert update.download.equals(UpdateCheck.RELEASES + "/download/v1.10.0/" + apk);
        assert update.shouldShow(false, null);
        assert !update.shouldShow(false, "1.10.0");
        assert update.shouldShow(true, "1.10.0");
        UpdateCheck next = UpdateCheck.compare("1.9.0", "v1.11.0", body, assets);
        assert next.download == null && next.shouldShow(false, "1.10.0");
        assert !UpdateCheck.compare("1.10.0", "v1.10.0", "", assets).shouldShow(false, null);
        assert !UpdateCheck.compare("2.0.0", "v1.10.0", "", assets).shouldShow(false, null);
        UpdateCheck error = new UpdateCheck("Error", "Offline", null, null);
        assert !error.shouldShow(false, null) && error.shouldShow(true, null);
        assert UpdateCheck.compare("1.10.0-rc.1", "1.10.0", "", assets).download != null;
        assert UpdateCheck.compare("1.10.0", "v1.10.0", "", assets).download == null;
        assert UpdateCheck.compare("2.0.0", "v1.10.0", "", assets).download == null;
        assert UpdateCheck.compare("1.0.0", "v1.11.0", "", assets).download == null;
        for (String tag : new String[]{"v1.10.0-beta", "v1.10.0/../../bad", "invalid"}) {
            try {
                UpdateCheck.compare("1.0.0", tag, body, assets);
                throw new AssertionError(tag);
            } catch (IllegalArgumentException expected) {
                // Only stable version tags can become download URLs.
            }
        }
        System.out.println("Android update checks passed.");
    }
}
