<p align="center">
  <img src="assets/logo.png" width="88" alt="DVK GUI">
</p>

<h1 align="center">DVK GUI for Android</h1>

<p align="center">
  Offline paleointensity analysis from paired RESET demagnetization measurements<br>
  <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.1/DVK_GUI_1.1.1_Android.apk"><strong>Download Android APK · v1.1.1</strong></a>
  · <a href="release/examples/">Example data</a>
  · <a href="../README.md">Desktop guide</a>
</p>

Use DVK GUI on a phone or tablet to inspect paired measurements, choose a temperature interval for each specimen, and see how sensitive the field estimate is to either endpoint. Save a portable `.dvk` project to continue on the desktop.

## Install

Open the APK on **Android 8.0 or later**. If Android prompts you, allow your file manager to install the APK. For an upgrade, save your project first and install over the previous official version.

The app runs locally in Android System WebView. No server or Python installation is required. If the opening screen stalls or a compressed file fails to open, update Android System WebView or Chrome and reopen DVK GUI.

## Try the built-in specimen

On first launch, the app opens **S01**, a synthetic specimen measured with a laboratory field of **50 µT**. To return to it later, save your work before choosing **Import data → Clear local data and restore example**.

1. Inspect the full temperature range and the six plots.
2. Set **Lower** to **100 °C** and **Upper** to **400 °C**, then tap **Apply range**.
3. Compare the two fits. Both use the same measurements, but the shorter interval excludes three paired steps.

| S01 interval | Paired steps | Paleointensity ± 2σ |
| --- | ---: | ---: |
| 0–580 °C | 7 | 42.408 ± 1.237 µT |
| 100–400 °C | 4 | 44.843 ± 1.807 µT |

Tap **Search all ranges** to compare all 15 candidate intervals. Tap a valid heatmap cell or table row to apply that interval and redraw the plots. Gray cells indicate unavailable ranges or missing values.

The table ranks intervals by **max ΔB**, the largest absolute change in the estimate when one endpoint moves by one temperature step. A small change is easier to interpret when several neighboring intervals are available. Inspect the neighbor count, plots and fit quality together. The search table reports **1σ**, while the specimen summary shows **2σ**.

## Import your measurements

Tap **Import data**, select the files below, then tap **Analyze**. Save the current project first if you want to keep it.

| File | What to supply |
| --- | --- |
| [Round 1](release/examples/R1.csv) | First measurement round |
| [Round 2](release/examples/R2.csv) | Second round with matching specimen names |
| [Lab field](release/examples/lab_field.csv) | One positive field in µT per specimen. Optional when both rounds include `lab_f`. |

Use the example headers in each measurement file. For example, the first row of Round 1 is

```csv
specimen,treatment,treatment_type,moment,lab_f,dec_s,inc_s
S01,0,T,1.0,50,25.0,46.0
```

Each specimen needs at least three temperatures shared by both rounds. The mobile fit excludes check steps. Use UTF-8 CSV, tab-delimited text or the first worksheet of an XLSX workbook. Convert legacy XLS files before importing. Each input file can be up to 24 MiB.

## Review, export and resume

- **Switch specimens** with the **←** and **→** buttons or choose a name from the list. Each specimen keeps its own temperature interval.
- **Compare specimens** under **Filter and export specimens**. Filter by name, minimum *n*, maximum β or minimum FRAC. **Export visible rows as CSV** saves only the matching fits.
- **Export an interval search** with **Export ranges as CSV**. Save individual plots and the heatmap as SVG for figures.
- **Save project** writes a portable `.dvk` file with the input measurements, selected specimen, intervals and filters. Use **Open project** to resume. Projects can be up to 76 MiB. Keep a saved copy before clearing app data or uninstalling.

### Desktop compatibility

Android opens compatible version 1 DVK and ipRESET projects and writes DVK version 1. It uses default plot styles and a subset of the desktop screening rules. Additional desktop rules, styles and zoom settings survive a round trip. Use the [desktop application](../README.md) to review curvature, full statistics and screening results before reporting estimates.

## Build from source

The [Java activity](src/MainActivity.java) hosts the [bundled interface and analysis code](assets/) and uses the Android document picker for file access. The package ID is `org.ppml.dvk` (minimum API 26, target API 35).

On Windows, install PowerShell 7, JDK 17 or 18, Android SDK Platform 35 and Build Tools 35.0.0. Set `JAVA_HOME` and `ANDROID_HOME`, or pass `-Jdk` and `-Sdk` to [build.ps1](build.ps1). Run these commands from `DVK_Android/`.

```powershell
# Run once only if you need a new signing identity for your own distribution.
.\build.ps1 -InitKey

# Build with the existing signing identity.
.\build.ps1
python tests/verify_release.py
```

The build writes a signed APK, SHA-256 checksum and distribution ZIP to `release/`. The verification script checks the packaged assets, archive contents and checksum.

For upgrades, reuse the original signing key, increment `versionCode`, update `versionName` in [AndroidManifest.xml](AndroidManifest.xml) and revise the [installation guide](release/INSTALL.txt). A privately signed build cannot update an official installation.

Keep the keystore and password private. Back up both securely before moving computers. The default signing directory is `%LOCALAPPDATA%\DVK\signing`. Windows protects `password.dpapi` under the current account.

<details>
<summary>Release certificate and development tests</summary>

Original release certificate SHA-256 fingerprint

```text
0a2b0cebdf3b18591056b62d7487ade4bba7876ea7ab6306e314d3f4110e6a67
```

Use Node.js for the JavaScript tests and the repository's Python environment for desktop comparisons. Browser tests require the indicated browser or Playwright setup.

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

Repeat the comparisons when either analysis implementation changes. On a physical device, also check rotation, split screen, file selection, reopening saved projects and upgrades with the same signing key.

</details>
