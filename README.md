<p align="center">
  <img src="icon/DVKlogo.png" width="92" height="92" alt="DVK GUI application icon">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="icon/PPMLlogo.png" width="92" height="92" alt="PPML laboratory logo">
</p>

<h1 align="center">DVK GUI</h1>

<p align="center">
  Paleointensity analysis from paired RESET demagnetization measurements<br>
  Developed by <strong>Mengqing Wang</strong> and <strong>Shaochen Hu</strong><br>
  Paleomagnetism and Planetary Magnetism Laboratory<br>
  School of Geophysics and Geomatics, China University of Geosciences
</p>

<p align="center">
  <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_Setup_1.2.2_x64.exe"><strong>Download for Windows x64</strong></a>
  · <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_Android.apk"><strong>Download for Android</strong></a>
  · <a href="https://github.com/Shaochen4real/DVK_GUI/releases/tag/v1.2.2">All v1.2.2 downloads</a>
  · <a href="examples/">Example data</a>
</p>

DVK GUI estimates paleointensity from two rounds of RESET measurements. Inspect both rounds side by side, compare fits across specimens and share the measurements and analysis settings in a single `.dvk` project.

- **[Choose a temperature range](#compare-intervals)** for each specimen or apply one interval across a collection. The stability map shows how much the estimate changes when you move either endpoint by one step.
- **[Export figures in batches](#batch-figure-export)** for any combination of specimens and plots. Choose [one A4 page with six labeled panels](#a4-figure-example) or save the plots separately. An Excel workbook links each result to its figures.

![DVK GUI showing the RESET fit, moment curves and specimen statistics for S01 from 100 to 400 °C](docs/images/specimen.png)

*DVK GUI v1.2.2 · S01 · With a 50 µT laboratory field, the four paired steps from 100 to 400 °C give **44.84 ± 1.81 µT (2σ)** and **CAL = 0.9992**.*

[Install](#install) · [First analysis](#first-analysis) · [Input format](#input-format) · [Read the plots](#read-the-plots) · [Compare intervals](#compare-intervals) · [Screen specimens](#screen-specimens) · [Save and export](#save-and-export) · [Troubleshooting](#troubleshooting) · [Run from source](#run-from-source)

## Install

Download the package for your system from [Releases](https://github.com/Shaochen4real/DVK_GUI/releases). Desktop packages include Python. See the [Android guide](DVK_Android/README.md) for phone and tablet controls.

| System | Package | How to start |
| --- | --- | --- |
| Windows x64 | [Setup executable](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_Setup_1.2.2_x64.exe) | Run the installer, then open **DVK GUI** from the Start menu. |
| Android 8.0 or later | [Signed APK](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_Android.apk) | Open the APK on your device. See the [Android installation guide](DVK_Android/release/INSTALL.txt). |
| Apple Silicon, macOS 14 or later | [DMG](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS_arm64.dmg) or [ARM64 ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS_arm64.zip) | Open the DMG or extract the ZIP and drag **DVK GUI.app** to Applications. |
| Intel Mac, macOS 14 or later | [DMG](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS_x86_64.dmg) or [Intel ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS_x86_64.zip) | Open the DMG or extract the ZIP and drag the app to Applications. |
| Intel Mac, macOS 12 or 13 | [DMG](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS12_x86_64.dmg) or [Monterey-compatible ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_macOS12_x86_64.zip) | Use this Intel build on older systems. |
| Linux x86-64 | [Debian package](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_linux_x86_64.deb) or [portable archive](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/DVK_GUI_1.2.2_linux_x86_64.tar.gz) | On a compatible Debian-based desktop, run `sudo apt install ./DVK_GUI_1.2.2_linux_x86_64.deb` and start `dvk-gui`. For the archive, extract it and run `./DVK_GUI/DVKGUI`. |

The Windows installer is unsigned. The v1.2.2 Mac packages lack Apple Developer ID signing and notarization. If your system blocks the app, you can [run from source](#run-from-source). The Linux portable build still needs desktop libraries listed in its `README.txt`. To check a download, compare its SHA-256 digest with [SHA256SUMS.txt](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.2.2/SHA256SUMS.txt).

### Software updates

Update reminders are available from v1.2.1 onward. Save your project before installing an update.

DVK GUI checks GitHub in the background at startup on desktop and Android. A dialog appears only when a newer stable release is available. It shows the release notes and a download for your system. Downloads open in your browser.

On Mac, DVK GUI checks your processor and macOS version and offers a DMG when available. Debian and Ubuntu systems prefer the DEB package. Other supported Linux systems use the portable archive. If no matching package is listed, use the GitHub link to review the available files.

Choose **Ignore update** to dismiss the reminder until the next launch. To skip that version on future launches, select **Remember this choice** before choosing **Ignore update**. The box starts unchecked. A newer release will prompt you again.

You can check manually even for a version you skipped. Open **Help → About This App** on desktop or **Help and About → Check for updates** on Android. On desktop, **About This App** also shows your installed version, paper references and an offline quick start. Open **Help → Help** for this guide.

<p align="center">
  <img src="docs/images/about.png" width="500" alt="About DVK GUI showing version 1.2.2, the update status and the Check again button">
</p>

## First analysis

Use the synthetic specimen **S01** to reproduce the opening figure. Download the [v1.2.2 source ZIP](https://github.com/Shaochen4real/DVK_GUI/archive/refs/tags/v1.2.2.zip), extract it, and open the `examples` folder. If you already have the repository, the same files are in [examples](examples/).

1. Open **File → Read Data**. Choose [R1.csv](examples/R1.csv) for Round 1, [R2.csv](examples/R2.csv) for Round 2, and [lab_field.csv](examples/lab_field.csv) for the laboratory field.
2. Click **Process Data**. The first specimen appears automatically. For larger datasets, use the arrows beside **Current Specimen** to move through the list, or select a specimen directly. Each specimen keeps its own temperature range.
3. Set the lower temperature to **100 °C** and the upper temperature to **400 °C**. Alternatively, choose **File → Load Temperature** and open [temperatures.csv](examples/temperatures.csv).
4. Check the result against the table below, then press **Ctrl+S** to save the project.

<p align="center">
  <img src="docs/images/import.png" width="500" alt="Select Data Files dialog with the two measurement rounds and the laboratory field file ready to process">
</p>

| S01 check | Expected value |
| --- | --- |
| Initial moments (R1 and R2) | 1.0 × 10⁻⁶ and 1.18 × 10⁻⁶ A·m² |
| Selected steps | 100, 200, 300 and 400 °C |
| Laboratory field | 50 µT |
| Estimated field | 44.8433 µT |
| Uncertainty | 0.9037 µT at 1σ, or 1.8074 µT at 2σ |
| Fit statistics | n = 4, β ≈ 0.02015, FRAC ≈ 0.5214, q ≈ 16.36 |
| CAL and SCAT | CAL ≈ 0.9992, SCAT passes at β ≤ 0.1 |
| NRM direction | MAD ≈ 2.87°, DANG ≈ 3.40° |
| CoRM direction | MAD ≈ 2.96°, DANG ≈ 3.53° |

The main window rounds the result to **44.84 ± 1.81 µT**. The temperature search reports **1σ**. The main result, batch table and exported result error use **2σ**. Both uncertainty values above describe the same fit.

## Input format

Prepare two measurement tables and one laboratory field table. Use CSV, tab-delimited TXT or Excel (`.xlsx` or `.xls`, first worksheet). Use the headers below. The original headers without unit suffixes are also accepted and use the same units. Each measurement row describes one specimen at one treatment step.

| Column | Where | Meaning | Example |
| --- | --- | --- | --- |
| `specimen` | All three tables | Matching specimen identifier | S01 |
| `treatment (°C)` | Both rounds | Temperature in °C | 100 |
| `treatment_type` | Both rounds | Treatment code, `T` for the thermal example | T |
| `moment (A·m²)` | Both rounds | Magnetic moment in ampere square metres | `9.3e-7` |
| `dec_s (°)`, `inc_s (°)` | Both rounds | Specimen declination and inclination in degrees | 25.8, 46.2 |
| `lab_f (µT)` | Laboratory field table | Applied laboratory field in µT | 50 |

**Enter magnetic moments in A·m² in both rounds.** Use numbers, including scientific notation, without unit symbols in the cells. The importer keeps floating-point precision without rounding to four significant digits or applying a scale factor. For example, 0.93 µA·m² is `9.3e-7` A·m². Multiply values in µA·m² by 10⁻⁶ or values in emu by 10⁻³ before import. Leave values already in A·m² unchanged.

**Earlier files and projects.** Earlier builds multiplied every moment by 10⁻⁶. Since the refreshed v1.2.0 release, DVK GUI reads the original numbers directly, including when reopening a project. Check the source units before comparing absolute moments. If the original files used µA·m², convert both rounds and reimport them. The updated example files already use A·m².

The optional [temperature file](examples/temperatures.csv) uses `specimen`, `lower temperature (°C)` and `upper temperature (°C)`.

**Supply all three files in the desktop import dialog.** The round examples also contain `lab_f`, but the importer takes the field from the separate table. Give each specimen one field row. If the same identifier appears twice, the first entry is used.

Keep specimen names identical across files. An identifier such as `S01` avoids losing leading zeros when a spreadsheet interprets a name as a number. Use **File → Data View** to inspect each loaded table. Check that the two rounds share the temperatures you want to fit.

## Read the plots

Change **Lower** and **Upper** under **Temperature Range** and watch the field estimate and **SPD parameters** update. Scroll down inside **Specimen Plots** to see all three rows. The middle and bottom rows show Round 1 on the left and Round 2 on the right.

![All six panels for S01, including orthogonal projections and equal-area plots for both rounds](docs/images/six-plots.png)

| View | What to look for |
| --- | --- |
| RESET fit, top left | The green points span 100–400 °C. Temperature labels move away from markers, the curve and the fit. Thin guide lines connect more distant labels to their steps. |
| Moment versus temperature, top right | Compare the remaining NRM (blue) and CoRM (red). Look for abrupt changes near either endpoint. |
| Zijderveld plots, one per round | Filled circles show N and open circles show UP. Each round labels the component with the larger root mean square over the full series. Look for NRM and the final temperature first. Intermediate labels use measured steps that fit the available space. |
| Equal-area plots, one per round | Inspect the directional paths and look for isolated directions or changes across the interval. |

Hold **Ctrl** and scroll to zoom the plots together. **Ctrl+0** fits them to the window width. Use **Style** to change plot appearance. Each panel has an **Export** button for PNG (300 dpi), PDF or SVG.

The **RESET Results** panel shows **Paleointensity (μT)** with its 2σ uncertainty and **B<sub>Input</sub> (μT)** for the laboratory field. Compare the directional changes in each round with the maximum angular deviation (MAD) and deviation angle (DANG) shown alongside them.

**CAL** (corrected Arai linearity) appears on the third row. It is the squared Pearson correlation between CoRM unblocked and NRM remaining for the selected paired steps. S01 gives **0.9992** at 100–400 °C. With fewer than three pairs, CAL is unavailable. Results and figure summary workbooks store the unrounded value.

The signed estimate is −slope × laboratory field. A positive slope gives a negative estimate in the results, temperature search and exports. Batch Filter applies only the rules you select. To exclude negative estimates, add a field threshold.

## Compare intervals

<p align="center">
  <img src="docs/images/temperature-range.png" width="250" alt="Temperature Range set to 100–400 °C with buttons to apply the range to all specimens or search other intervals">
</p>

Set **Lower** and **Upper** to update the current specimen. For S01, narrowing the interval from **0–580 °C** to **100–400 °C** raises the estimated field by **2.44 µT** and increases the 2σ uncertainty.

To reuse both endpoints, click **Apply to all specimens** and confirm. Specimens missing an endpoint or without a valid fit keep their previous ranges. The warning lists skipped specimens under **Show Details**.

Click **Search temperature ranges** or choose **Analysis → Temperature Search and Stability Map** to compare every contiguous interval with at least three temperatures shared by both rounds. S01 has seven shared temperatures and **15 candidate intervals**.

![Temperature search for S01 with the stability map and the corresponding table of candidate fits](docs/images/temperature-search.png)

1. Read the lower temperature on the horizontal axis and the upper temperature on the vertical axis. Click a cell or table row to inspect a candidate. The orange outline marks the selected cell. The specimen keeps its current fit while you browse.
2. Use **Heatmap** to switch between field, uncertainty, stability and other metrics. Gray cells are unavailable or excluded.
3. Narrow the table with **Min steps**, **Min neighbors**, **Max β** or **Min FRAC**. Use **Export shown rows** for a CSV of the displayed candidates or **Save heatmap** for a figure.
4. Click **Apply range** to update the specimen. Choose **Cancel** to leave the current interval unchanged.

### What does Max ΔB measure?

Move one endpoint by one shared temperature step and hold the other fixed. Repeat for each possible move. **Max ΔB** is the largest absolute change in the estimated field among those successful neighboring fits. The program calculates it before applying display filters. A small value means the estimate changes little under the moves available.

The example illustrates why the neighbor count matters.

| S01 interval | Steps | Field ± 2σ (µT) | Max ΔB (µT) | Valid neighbors | CAL |
| --- | ---: | ---: | ---: | ---: | ---: |
| 400–580 °C | 3 | 41.477 ± 3.826 | 0.075 | 1 | 0.9979 |
| 0–580 °C | 7 | 42.408 ± 1.237 | 0.502 | 2 | 0.9989 |
| 100–400 °C | 4 | 44.843 ± 1.807 | 1.965 | 4 | 0.9992 |

The first interval ranks highly for stability, but only one endpoint move could be tested. Set **Min neighbors** to **4** to see intervals tested in all four directions. Inspect the plots, uncertainty and fit statistics before choosing a range. For the next example, keep **100–400 °C**.

## Screen specimens

Open **Analysis → Batch Filter** to compare the current fit of each specimen. The filter leaves the temperature ranges unchanged.

![Batch Filter showing S01 passing the example rules for n and beta](docs/images/batch-filter.png)

Try **Add rule** twice and set **n ≥ 4** and **β ≤ 0.1**. S01 passes both at 100–400 °C. These thresholds illustrate the controls. Choose criteria appropriate to your study.

**SCAT follows the β upper bound.** The smallest nonnegative limit from β <, ≤ or = rules sets the scatter box for the displayed fit and exports. Removing those rules restores 0.1. A limit of 0.5 or higher leaves SCAT unavailable because the bounding slopes no longer define the box. SCAT affects screening only when you add a SCAT rule.

In **Temperature Search**, **Max β** overrides that limit for the preview and its CSV. Turning it off restores the batch limit. Applying a range keeps the batch rules unchanged.

- Search by specimen name and switch between **All**, **Passed** and **Failed**. Every active rule must pass. Comparisons use unrounded values, and missing values fail the corresponding rule. For SCAT, use 1 for true and 0 for false.
- Read the **Reason** column for failed rows. Double-click a row or choose **View specimen** to inspect its plots. Reopen the filter after adjusting a fit.
- Choose **Export visible rows** to keep the displayed subset, criteria and outcomes. The main **Export Data** command includes all specimens.

## Save and export

| Goal | Command | Output |
| --- | --- | --- |
| Resume the analysis or share it with a collaborator | **File → Save Project** (Ctrl+S), **Save Project As** (Ctrl+Shift+S) | Portable `.dvk` project |
| Reopen an analysis | **File → Open Project** (Ctrl+O) | Recomputed fits with saved ranges, selection, filters, plot styles and zoom |
| Save selected plots and a linked workbook | **Export Data → Export Figures** | Figures and `Specimen Summary.xlsx` |
| Report all current specimen fits | **Export Data → Export Data** | Results, temperature bounds, field, 2σ error and fit statistics |
| Reuse the same intervals | **Export Data → Export Temperature** | One row per specimen with the lower and upper bounds |
| Apply saved intervals to loaded data | **File → Load Temperature** | Updated fits and a summary of skipped rows |

### Batch figure export

Open **Export Data → Export Figures**. By default, DVK GUI selects **all specimens**, **all six plots** and **PNG**. Adjust either list, choose PNG, PDF, SVG, TIFF or JPEG, then click **Choose folder**. Each figure uses the specimen’s current temperature range and plot style.

To save one image per specimen, clear the figure list with **Clear all** and select **All six plots (A4 portrait, 3 rows × 2 columns)**. You can also select individual plots alongside the combined image.

<p align="center">
  <img src="docs/images/export-figures.png" width="820" alt="Export Figures with S01 and only All six plots selected, producing one combined PNG">
</p>

With the selection shown above, `DVK Figures` contains [`S01_Combined.png`](docs/images/S01_Combined.png) and `Specimen Summary.xlsx`. Selecting multiple figures creates a separate folder for each specimen.

### A4 figure example

The combined figure fits one portrait A4 page (210 × 297 mm). **A–B** show the RESET fit and moment curves. **C–D** show the two Zijderveld projections. **E–F** show the corresponding equal-area plots. The export adjusts text, markers and spacing for print while keeping your individual plot settings.

<p align="center">
  <a href="docs/images/S01_Combined.png"><img src="docs/images/S01_Combined.png" width="720" alt="S01 at 100–400 °C on one A4 page with panels A–F and automatic temperature labels"></a>
</p>

Choose PDF and print at **actual size** for an A4 copy. PNG, JPEG and TIFF exports are **2480 × 3508 pixels at 300 dpi**. Choose SVG for vector artwork on either platform.

Open **Specimen Summary.xlsx** to review temperature bounds, paleointensity, 2σ uncertainty, laboratory field, MAD, DANG and fit statistics. Click a filename to open its figure. Keep the workbook and images together so the links work. On Android, extract the exported ZIP first.

### Data tables

Result and temperature tables can be saved as Excel, CSV or tab-delimited text. To prepare a range table by hand, follow [temperatures.csv](examples/temperatures.csv).

```csv
specimen,lower temperature (°C),upper temperature (°C)
S01,100,400
```

Both endpoints must match measured steps, and the lower bound must be smaller. Check the import summary for unmatched identifiers or failed fits.

**Before sharing a project**, remember that a `.dvk` file embeds copies of the input measurements. The recipient can reopen it without the original files. If you only want to share estimates, send the exported results table.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| **Process Data** is disabled | Select both rounds and the separate laboratory field file, even if the round tables include `lab_f`. |
| The example gives a different field | Check the round order, the 50 µT field and the 100–400 °C bounds. Selecting a search row only previews it. Click **Apply range** to change the fit. |
| No intervals appear | Reset the search filters and check for at least three distinct shared temperatures. Some intervals may fail to fit. |
| A batch export includes unexpected specimens | Select **Passed** or **Failed** and use **Export visible rows** inside the filter dialog. |
| A specimen loses its leading zeros | Use the same alphanumeric identifier in both rounds, the field table and any temperature table. |

## Run from source

For development, use Python 3.12. From the repository root, create a virtual environment once.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS and Linux. Then install the runtime dependencies and start the application.

```sh
python -m pip install -r requirements.txt
python -m src
```

### Tests

```sh
python -m pip install -r requirements.txt "pytest>=8" "hypothesis>=6"
python -m pytest src/tests
```

### Windows installer

Use 64-bit Python and Inno Setup 6. Set the release version in [installer.iss](installer.iss), then run the following in the activated PowerShell session. The installer is written to `dist/`.

```powershell
python -m pip install -r requirements.txt "PyInstaller>=6.10,<7" "Pillow>=10"
.\scripts\package_windows.ps1
```

### Other builds

The [Linux](scripts/package_linux.py) and [macOS](scripts/package_macos.py) packaging scripts use `uv` and share [pinned dependencies](scripts/requirements-bundle.txt) for the bundled Python runtime.

For the optional Nuitka builds ([Windows](scripts/build.ps1) or [macOS](scripts/build_mac.sh)), install the build tools first.

```sh
python -m pip install -r requirements.txt "nuitka>=2.0" "zstandard>=0.21.0" "ordered-set>=4.1.0"
```
