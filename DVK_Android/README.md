# DVK GUI Android

DVK GUI runs offline on Android 8.0 and later. See the [installation guide](release/INSTALL.txt) for input formats and limits. A Java activity loads bundled assets in Android System WebView and uses the system document picker for imports and exports. No server or Python runtime is required. The package is `org.ppml.dvk` (minimum API 26, target API 35).

## Build and upgrade

Use PowerShell 7 on Windows, JDK 17 or 18, Android SDK Platform 35 and Build Tools 35.0.0. Set ANDROID_HOME and JAVA_HOME or pass -Sdk and -Jdk. Run these commands from this directory.

```powershell
# Only initialize a key once for a new distribution with no existing signing identity.
.\build.ps1 -InitKey
# Build and sign with the existing key.
.\build.ps1
```

The script uses aapt2, D8, zipalign and apksigner to produce an APK, checksum and distribution ZIP in `release/`. For upgrades, increment versionCode, update versionName in AndroidManifest.xml, revise INSTALL.txt and reuse the original signing key. Distribute the APK or ZIP.

Keep secure backups of dvk-release.p12 and its password. The default directory is `%LOCALAPPDATA%\DVK\signing`. Windows protects password.dpapi under the current account. Save the password in a password manager before migrating or reinstalling Windows. Never publish credentials or backups. The original signing certificate has SHA-256 fingerprint `0a2b0cebdf3b18591056b62d7487ade4bba7876ea7ab6306e314d3f4110e6a67`.

## Verification

```powershell
node --test tests/*.test.js
..\.venv\Scripts\python -B tests/compare_desktop.py
..\.venv\Scripts\python -B tests/check_xlsx.py 'C:\Program Files\Google\Chrome\Application\chrome.exe'
# Requires Playwright and Chromium. Set BROWSER_EXE to use Edge.
node tests/ui.test.js
..\.venv\Scripts\python -B tests/compare_plots.py
..\.venv\Scripts\python -B tests/check_project.py
python tests/verify_release.py
```

The comparison tests use repository examples. Repeat them when the independent desktop Python implementation changes. Browser tests simulate the save bridge across six viewport sizes. On a device, check first launch, rotation, split screen, file selection, reopening saved projects and upgrades signed with the same key.


