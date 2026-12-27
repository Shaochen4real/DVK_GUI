<p align="center">
  <img src="icon/DVKlogo.png" width="92" height="92" alt="DVK GUI application icon">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/images/ppml.png" width="92" height="92" alt="PPML laboratory logo">
</p>

<h1 align="center">DVK GUI</h1>

<p align="center">
  Paleointensity analysis from paired RESET demagnetization measurements<br>
  Developed by <strong>Mengqing Wang</strong> and <strong>Shaochen Hu</strong><br>
  Paleomagnetism and Planetary Magnetism Laboratory<br>
  School of Geophysics and Geomatics, China University of Geosciences
</p>

<p align="center">
  <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_Setup_1.1.2_x64.exe"><strong>Download for Windows x64</strong></a>
  · <a href="https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_Android.apk"><strong>Download for Android</strong></a>
  · <a href="https://github.com/Shaochen4real/DVK_GUI/releases/tag/v1.1.2">All v1.1.2 downloads</a>
  · <a href="examples/">Example data</a>
</p>

DVK GUI lets you examine both demagnetization rounds side by side, choose a temperature interval for each specimen, and see how the inferred field changes when you move either endpoint. You can compare fits across a collection and share the measurements and analysis settings in a single `.dvk` file.

![DVK GUI showing the RESET fit, moment curves and specimen statistics for S01 from 100 to 400 °C](docs/images/specimen.png)

*The Windows 1.1.2 example uses a laboratory field of 50 µT. Four paired steps from 100 to 400 °C give a paleointensity estimate of **44.84 ± 1.81 µT (2σ)**.*

[Install](#install) · [First analysis](#first-analysis) · [Input format](#input-format) · [Read the plots](#read-the-plots) · [Compare intervals](#compare-intervals) · [Screen specimens](#screen-specimens) · [Save and export](#save-and-export) · [Troubleshooting](#troubleshooting) · [Run from source](#run-from-source)

## Install

Download the package for your system from [Releases](https://github.com/Shaochen4real/DVK_GUI/releases). Desktop packages include Python. The guide below follows the desktop app. Some screenshots show earlier labels. See the [Android guide](DVK_Android/README.md) for phone and tablet controls.

| System | Package | How to start |
| --- | --- | --- |
| Windows x64 | [Setup executable](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_Setup_1.1.2_x64.exe) | Run the installer, then open **DVK GUI** from the Start menu. |
| Android 8.0 or later | [Signed APK](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_Android.apk) | Open the APK on your device. See the [Android installation guide](DVK_Android/release/INSTALL.txt). |
| Apple Silicon, macOS 14 or later | [ARM64 ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_macOS_arm64.zip) | Extract with Finder and drag **DVK GUI.app** to Applications. |
| Intel Mac, macOS 14 or later | [Intel ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_macOS_x86_64.zip) | Extract with Finder and drag the app to Applications. |
| Intel Mac, macOS 12 or 13 | [Monterey-compatible ZIP](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_macOS12_x86_64.zip) | Use this Intel build on older systems. |
| Linux x86-64 | [Debian package](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_linux_x86_64.deb) or [portable archive](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/DVK_GUI_1.1.2_linux_x86_64.tar.gz) | On a compatible Debian-based desktop, run `sudo apt install ./DVK_GUI_1.1.2_linux_x86_64.deb` and start `dvk-gui`. For the archive, extract it and run `./DVK_GUI/DVKGUI`. |

The v1.1.2 Mac packages lack Apple Developer ID signing and notarization. If your system blocks the app, you can [run from source](#run-from-source). The Linux portable build still needs desktop libraries listed in its `README.txt`. To check a download, compare its SHA-256 digest with [SHA256SUMS.txt](https://github.com/Shaochen4real/DVK_GUI/releases/download/v1.1.2/SHA256SUMS.txt).

Open **Help → Help** for this guide. **Help → About This App** shows your installed version, paper references and an offline quick start. Opening the dialog checks GitHub for the latest stable release. You can retry the check or open the release page to download an update.

## First analysis

Use the synthetic specimen **S01** to reproduce the opening figure. Download the [v1.1.2 source ZIP](https://github.com/Shaochen4real/DVK_GUI/archive/refs/tags/v1.1.2.zip), extract it, and open the `examples` folder. If you already have the repository, the same files are in [examples](examples/).

1. Open **File → Read Data**. Choose [R1.csv](examples/R1.csv) for Round 1, [R2.csv](examples/R2.csv) for Round 2, and [lab_field.csv](examples/lab_field.csv) for the laboratory field.
2. Click **Process Data**. The first specimen appears automatically. For larger datasets, use the arrows beside **Current Specimen** to move through the list, or select a specimen directly. Each specimen keeps its own temperature range.
3. Set the lower temperature to **100 °C** and the upper temperature to **400 °C**. Alternatively, choose **File → Load Temperature** and open [temperatures.csv](examples/temperatures.csv).
4. Check the result against the table below, then press **Ctrl+S** to save the project.

<p align="center">
  <img src="docs/images/import.png" width="500" alt="Select Data Files dialog with the two measurement rounds and the laboratory field file ready to process">
</p>

| S01 check | Expected value |
| --- | --- |
| Selected steps | 100, 200, 300 and 400 °C |
| Laboratory field | 50 µT |
| Estimated field | 44.8433 µT |
| Uncertainty | 0.9037 µT at 1σ, or 1.8074 µT at 2σ |
| Fit statistics | n = 4, β ≈ 0.0202, FRAC ≈ 0.5214 |

The temperature search reports **1σ**. The main result, batch table and exported result error use **2σ**. Both uncertainty values above describe the same fit.

## Input format

Prepare two measurement tables and one laboratory field table. Use CSV, tab-delimited TXT or Excel (`.xlsx` or `.xls`, first worksheet). Keep the column headers exactly as shown. Each measurement row describes one specimen at one treatment step.

| Column | Where | Meaning | Example |
| --- | --- | --- | --- |
| `specimen` | All three tables | Matching specimen identifier | S01 |
| `treatment` | Both rounds | Temperature in °C | 100 |
| `treatment_type` | Both rounds | Treatment code, `T` for the thermal example | T |
| `moment` | Both rounds | Magnetic moment, using consistent units across rounds | 0.93 |
| `dec_s`, `inc_s` | Both rounds | Specimen declination and inclination in degrees | 25.8, 46.2 |
| `lab_f` | Laboratory field table | Applied laboratory field in µT | 50 |

**Supply all three files in the v1.1.2 import dialog.** The round examples also contain `lab_f`, but the importer takes the field from the separate table. Give each specimen one field row. If the same identifier appears twice, the first entry is used.

Keep specimen names identical across files. An identifier such as `S01` avoids losing leading zeros when a spreadsheet interprets a name as a number. Use **File → Data View** to inspect each loaded table. Check that the two rounds share the temperatures you want to fit.

## Read the plots

Change **Lower** and **Upper** under **Temperature Range** and watch the field estimate and **SPD parameters** update. Scroll down inside **Specimen Plots** to see all three rows. The middle and bottom rows show Round 1 on the left and Round 2 on the right.

![All six panels for S01, including orthogonal projections and equal-area plots for both rounds](docs/images/six-plots.png)

| View | What to look for |
| --- | --- |
| RESET fit, top left | The green points in the example span 100–400 °C. Examine their scatter about the fitted line. Move one endpoint and check how much the field estimate changes. |
| Moment versus temperature, top right | Compare the remaining NRM (blue) and CoRM (red). Look for abrupt changes near either endpoint. |
| Zijderveld plots, one per round | Follow the orthogonal projections through the selected steps. Compare changes in direction with the maximum angular deviation (MAD) and deviation angle (DANG) for each round. |
| Equal-area plots, one per round | Inspect the directional paths and look for isolated directions or changes across the interval. |

Hold **Ctrl** and scroll to zoom the plots together. **Ctrl+0** fits them to the window width. Use **Style** to change plot appearance. Each panel has an **Export** button for PNG (300 dpi), PDF or SVG.

The **RESET Results** panel shows **Paleointensity (μT)** with its 2σ uncertainty and **B<sub>Input</sub> (μT)** for the laboratory field. The direction statistics for each round appear alongside them.

Use **Apply to all specimens** to reuse the current lower and upper temperatures throughout the collection. Confirm the interval before applying it. Specimens missing an endpoint or unable to produce a valid fit retain their previous range. Open the details of the warning to see which specimens were skipped.

## Compare intervals

Choose **Analysis → Temperature Search and Stability Map** or click **Search temperature ranges**. DVK GUI tries every contiguous interval with at least three distinct temperatures shared by both rounds. S01 has seven shared temperatures and yields **15 candidate intervals**.

![Temperature search for S01 with the stability map and the corresponding table of candidate fits](docs/images/temperature-search.png)

1. Read the lower temperature on the horizontal axis and the upper temperature on the vertical axis. Click a cell or table row to inspect a candidate. The orange outline marks the selected cell. The specimen keeps its current fit while you browse.
2. Use **Heatmap** to switch between field, uncertainty, stability and other metrics. Gray cells are unavailable or excluded.
3. Narrow the table with **Min steps**, **Min neighbors**, **Max β** or **Min FRAC**. Use **Export shown rows** for a CSV of the displayed candidates or **Save heatmap** for a figure.
4. Click **Apply range** to update the specimen. Choose **Cancel** to leave the current interval unchanged.

### What does Max ΔB measure?

Move one endpoint by one shared temperature step and hold the other fixed. Repeat for each possible move. **Max ΔB** is the largest absolute change in the estimated field among those successful neighboring fits. The program calculates it before applying display filters. A small value means the estimate changes little under the moves available.

The example illustrates why the neighbor count matters.

| Interval | Steps | Field | Max ΔB | Valid neighbors |
| --- | ---: | ---: | ---: | ---: |
| 400–580 °C | 3 | 41.48 µT | 0.075 µT | 1 |
| 100–400 °C | 4 | 44.84 µT | 1.965 µT | 4 |

The first interval ranks highly for stability, but only one endpoint move could be tested. Set **Min neighbors** to **4** to see intervals tested in all four directions. Inspect the plots, uncertainty and fit statistics before choosing a range. For the next example, keep **100–400 °C**.

## Screen specimens

Open **Analysis → Batch Filter** to compare the current fit of each specimen. The filter leaves the temperature ranges unchanged.

![Batch Filter showing S01 passing the example rules for n and beta](docs/images/batch-filter.png)

Try **Add rule** twice and set **n ≥ 4** and **β ≤ 0.1**. S01 passes both at 100–400 °C. These thresholds illustrate the controls. Choose criteria appropriate to your study.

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

Choose **Export Data → Export Figures** and check the specimens and panels to include. The initial selection includes every specimen and all six plots. Select PNG (default), PDF, SVG, TIFF or JPEG, then choose a destination. Each plot uses its specimen’s current interval and the active plot style.

The desktop app creates a new **DVK Figures** folder. Android saves a ZIP with the same layout. Extract it before opening the workbook.

- **One plot per specimen** puts the images next to `Specimen Summary.xlsx`.
- **Multiple plots per specimen** creates one folder per specimen, such as `S01/S01_Rresetplot.png`.
- **Specimen Summary.xlsx** lists temperature bounds, paleointensity, 2σ, laboratory field, MAD, DANG and fit statistics. Use the links to open the corresponding figures. Keep the workbook and images together when moving an export.

### Data tables

Result and temperature tables can be saved as Excel, CSV or tab-delimited text. To prepare a range table by hand, follow [temperatures.csv](examples/temperatures.csv).

```csv
specimen,lower temperature,upper temperature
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
python -m pip install -r requirements-test.txt
python -m pytest src/tests
```

### Windows installer

Use 64-bit Python and Inno Setup 6. Set the release version in [installer.iss](installer.iss), then run the following in the activated PowerShell session. The installer is written to `dist/`.

```powershell
python -m pip install -r requirements-windows-build.txt
.\scripts\package_windows.ps1
```
