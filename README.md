# DVK GUI

DVK GUI estimates paleointensity from paired RESET demagnetization measurements.
Inspect specimen plots, compare temperature intervals, screen fits across a batch,
and save the analysis as a portable `.dvk` project.

Developed by Mengqing Wang and Shaochen Hu.

## Run from source

Use Python 3.12. From the repository root, create a virtual environment once.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or
`source .venv/bin/activate` on macOS and Linux. Then run

```sh
python -m pip install -r requirements.txt
python -m src
```

## Try the example

1. Choose **File → Read Data** and load `R1.csv`, `R2.csv` and `lab_field.csv` from [examples](examples/).
2. Select specimen **S01** and set the temperature range to **100–400 °C**. The fitted field should be **44.84 µT**.
3. Use **Analysis → Temperature Search and Stability Map** to compare fits. Save your project with **Ctrl+S**.

## Build a Windows installer

Install Inno Setup 6 and use 64-bit Python. In the activated environment, run

```powershell
python -m pip install -r requirements-windows-build.txt
.\scripts\package_windows.ps1
```

The installer is written to `dist/`. Set the release version in [installer.iss](installer.iss).

## Run the tests

```sh
python -m pip install -r requirements-test.txt
python -m pytest src/tests
```
