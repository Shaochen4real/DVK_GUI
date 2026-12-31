<p align="center">
  <img src="assets/logo.png" width="88" alt="DVK GUI">
</p>

<h1 align="center">DVK GUI for Android</h1>

<p align="center">
  Offline paleointensity analysis from paired RESET demagnetization measurements<br>
  <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_Android.apk"><strong>Download Android APK · v1.2.2</strong></a>
  · <a href="../examples/">Example data</a>
  · <a href="../README.md">Desktop guide</a>
</p>

Use DVK GUI on a phone or tablet to inspect paired measurements, choose a temperature interval for each specimen, and see how sensitive the field estimate is to either endpoint. Save a portable `.dvk` project to continue on the desktop.

![DVK GUI for Android showing S01 at 100–400 °C, the RESET fit and the magnetization curves](docs/images/overview.png)

*DVK GUI for Android v1.2.2 · S01 gives **44.843 ± 1.807 µT (2σ)** and **CAL = 0.9992** over 100–400 °C. The equal-area example below shows the latest source build. The other screenshots show the signed APK.*

## Install

Open the APK on **Android 8.0 or later**. If Android prompts you, allow your file manager to install the APK. For an upgrade, save your project first and install over the previous official version.

The app runs locally in Android System WebView. No server or Python installation is required. If the opening screen stalls or a compressed file fails to open, update Android System WebView or Chrome and reopen DVK GUI.

See the [installation guide](release/INSTALL.txt) for the official signing certificate fingerprint and steps to verify your APK.

Starting with v1.2.1, DVK GUI checks GitHub in the background at startup. Only a newer stable release triggers a reminder. Tap **Download APK** to start the download in your browser, or **GitHub** to review all files. The app uses its Internet permission for update checks. Analysis stays offline and no project or measurement data is sent.

Tap **Ignore update** to dismiss the reminder until the next launch. Select **Remember this choice** first to skip startup reminders for that version only. The box starts unchecked. **Help and About → Check for updates** still shows skipped releases.

## Try the built-in specimen

On first launch, the app opens **S01**, a synthetic specimen measured with a laboratory field of **50 µT**. To return to it later, save your work before choosing **Import data → Clear local data and restore example**.

1. Inspect the full temperature range and the six plots.
2. Set **Lower** to **100 °C** and **Upper** to **400 °C**, then tap **Apply range**.
3. Compare the two fits. Both use the same measurements, but the shorter interval excludes three paired steps.

| S01 interval | Paired steps | Paleointensity ± 2σ (µT) | β | FRAC | CAL |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0–580 °C | 7 | 42.408 ± 1.237 | 0.01459 | 0.9603 | 0.9989 |
| 100–400 °C | 4 | 44.843 ± 1.807 | 0.02015 | 0.5214 | 0.9992 |

### Compare temperature ranges

Tap **Search all ranges** to compare all 15 candidate intervals. Filter by minimum steps, neighbor count, β or FRAC. Tap a valid cell or row to update the fit. To inspect a range first, enable **Preview before applying** and confirm with **Apply preview**. Gray cells indicate unavailable ranges or missing values.

<p align="center">
  <img src="docs/images/search.png" width="640" alt="Stability map for S01 with the 100–400 °C interval outlined in orange and four neighboring fits">
</p>

The table ranks intervals by **max ΔB**, the largest absolute change in the estimate when one endpoint moves by one temperature step. A small change is easier to interpret when several neighboring intervals are available. Inspect the neighbor count, plots and fit quality together. The search table reports **1σ**, while the specimen summary shows **2σ**.

For S01, the orange cell at **100–400 °C** has **4 neighbors** and **max ΔB = 1.9651 µT**. The search table shows **0.9037 µT** at 1σ for this fit.

### Read the equal-area plots

![Round 1 and Round 2 equal-area plots with Down and Up in each legend](docs/images/equal-area.png)

Filled circles show downward directions and open circles show upward directions. The gray region shows the 95% confidence cone around the Fisher mean for the selected interval. The released v1.2.2 APK also marks the mean with a star.

Tap **View plotted values** under either plot to see the individual measurements and the mean direction (D, I), sample count and α95. The legend stays inside the figure when you export it.

## Import your measurements

Tap **Import data**, select the files below, then tap **Analyze**. Save the current project first if you want to keep it.

| File | What to supply |
| --- | --- |
| [Round 1](../examples/R1.csv) | First measurement round |
| [Round 2](../examples/R2.csv) | Second round with matching specimen names |
| [Lab field](../examples/lab_field.csv) | One positive field in µT per specimen. Optional when both rounds include `lab_f`. |

The first two measurements in [R1.csv](../examples/R1.csv) use the following headers and units.

```csv
specimen,treatment (°C),treatment_type,moment (A·m²),lab_f (µT),dec_s (°),inc_s (°)
S01,0,T,1.0e-6,50,25.0,46.0
S01,100,T,9.3e-7,50,25.8,46.2
```

Enter **magnetic moment in A·m²** in both rounds. The importer preserves floating-point precision without rounding to four significant digits or rescaling. For example, `9.3e-7` represents 0.93 µA·m². Convert µA·m² by multiplying by 10⁻⁶ and emu by 10⁻³. Leave A·m² unchanged. The built-in S01 example starts at `1.0e-6` A·m² in R1 and `1.18e-6` A·m² in R2.

The [lab field file](../examples/lab_field.csv) uses `specimen` and `lab_f (µT)`. The [temperature file](../examples/temperatures.csv) uses `specimen`, `lower temperature (°C)` and `upper temperature (°C)`. Headers without unit suffixes still work. The previous importer scaled moments by 10⁻⁶. Reopening a project now reads the original numbers as A·m², so check the source units and reimport converted files if needed.

Each specimen needs at least three temperatures shared by both rounds. The mobile fit excludes check steps. Use UTF-8 CSV, tab-delimited text or the first worksheet of an XLSX workbook. The reader also accepts ordinary Excel 97–2003 XLS tables. Convert older or complex sheets to XLSX first. Each input file can be up to 24 MiB.

## Work with a collection

- Use **←** and **→** or the specimen list to switch between fits. **Apply range** changes the current specimen. **Apply to all specimens** copies both endpoints to every compatible specimen. A skipped specimen keeps its previous fit.
- Open **Data and plot settings** to inspect source tables, import a [temperature table](../examples/temperatures.csv) or change colors, markers, line styles and zoom.
- Under **Filter and export specimens**, search by name, set thresholds or choose **Add rule**. Select **All**, **Passed** or **Failed** to inspect the results. The visible-row CSV includes the rules and reasons for failure.
- Positive slopes give negative field estimates. Filters compare unrounded statistics and apply only the rules you select.
- **CAL** shows the squared Pearson correlation of the selected RESET points below the laboratory field. It requires at least three pairs. The results and figure summary tables include its unrounded value.
- SCAT uses the tightest nonnegative β upper bound (including equality), or 0.1 by default. Limits of 0.5 or higher leave SCAT unavailable. Add a SCAT rule to screen by its result. The temperature search’s **Max β** overrides the limit only for the preview and its CSV.
- **Export Data** saves all results or temperature intervals as XLSX, CSV or tab-delimited TXT. **Save project** creates a portable `.dvk` copy with source files and analysis settings. Keep a copy before clearing app data or uninstalling.

## Export figures and results

1. Tap **Export Data → Export Figures**. All specimens and all six plots are checked initially. Use **None** and then check the items you want for a smaller export. To save one image per specimen, clear the figure list with **None** and select **All six plots (A4 portrait, 3 rows × 2 columns)**. The rows show RESET and moment versus temperature, both Zijderveld plots, then both equal-area plots. You can also select individual plots alongside the combined image.
2. Choose PNG (default), PDF, SVG, TIFF or JPEG. Tap **Save ZIP** and choose a destination in the Android file picker.
3. Extract the ZIP and open **Specimen Summary.xlsx**. Each row contains the specimen, temperature interval, paleointensity, 2σ uncertainty, laboratory field, directional statistics, fit quality and links to the images.

<p align="center">
  <img src="docs/images/export.png" width="360" alt="Export Figures on a phone with S01 and only All six plots selected for a single combined PNG and Excel summary">
</p>

The selection shown above produces one combined image and a linked workbook. Keep both files together after extracting the ZIP.

```text
Specimen Summary.xlsx
S01_Combined.png
```

If you select multiple figures, the ZIP puts each specimen’s images in a separate folder beside the workbook.

Version 1.2.2 adds automatic temperature label placement and A4 export. RESET labels avoid markers and fitted lines. In each Zijderveld round, labels follow the stronger N or UP component, starting with NRM and the last measured step. Intermediate labels use measured temperatures that fit the available space.

Combined figures use panels A–F on one portrait A4 page (210 × 297 mm). PNG, JPEG and TIFF exports are 2480 × 3508 pixels at 300 dpi. For printing at the intended size, choose PDF and print at 100%.

### Desktop compatibility

Android opens compatible DVK and ipRESET version 1 projects and saves DVK version 1. Projects can be up to 76 MiB. Saved ranges, screening rules, styles and zoom travel with the project. The Android fit uses shared primary steps. Check steps are excluded. Review datasets with different round endpoints in the [desktop application](../README.md).

Android uses its system file picker and exports batches as ZIP files. PDF figures contain high-resolution raster images. Choose SVG for vector output. Plot labels request Arial with an upright unit style. Devices without Arial substitute a system sans-serif font. **Help and About → User guide** opens this guide in an external browser.

## Build from source

The [Java activity](src/MainActivity.java) hosts the [bundled interface and analysis code](assets/) and uses the Android document picker for file access. The package ID is `org.ppml.dvk` (minimum API 26, target API 35).

On Windows, install PowerShell 7, JDK 17 or 18, Android SDK Platform 35 and Build Tools 35.0.0. Set `JAVA_HOME` and `ANDROID_HOME`, or pass `-Jdk` and `-Sdk` to [build.ps1](build.ps1). Run these commands from `DVK_Android/`.

```powershell
# Run once only if you need a new signing identity for your own distribution.
.\build.ps1 -InitKey

# Build with the existing signing identity.
.\build.ps1
```

The build writes a signed APK, SHA-256 checksum and distribution ZIP to `release/`. See the [development guide](DEVELOPMENT.md) for release verification, desktop comparisons and device tests.

For upgrades, reuse the original signing key, increment `versionCode`, update `versionName` in [AndroidManifest.xml](AndroidManifest.xml) and revise the [installation guide](release/INSTALL.txt). A privately signed build cannot update an official installation.

Keep the keystore and password private. Back up both securely before moving computers. The default signing directory is `%LOCALAPPDATA%\DVK\signing`. Windows protects `password.dpapi` under the current account.
