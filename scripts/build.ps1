# Nuitka build script for Windows (standalone onefolder)
# Optimized for minimal size and maximum performance
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

# Configuration variables
$APP_NAME = "DVKGUI"
$ENTRY_POINT = "src\app.py"
$OUTPUT_DIR = "dist\dvk"
$PRUNE_QT = $true
$PRUNE_MATPLOTLIB = $true
$PRUNE_MPL_STYLES = $true
$PRUNE_ULTRAPLOT = $true
$PRUNE_SAMPLE_DATA = $true

# Convert PNG to ICO if needed
$pngIcon = "icon\DVKlogo.png"
$icoIcon = "icon\DVKlogo.ico"

if (Test-Path $pngIcon) {
    if (-not (Test-Path $icoIcon) -or (Get-Item $pngIcon).LastWriteTimeUtc -gt (Get-Item $icoIcon).LastWriteTimeUtc) {
        Write-Host "Converting PNG icon to ICO format..." -ForegroundColor Cyan
        python -c @"
from PIL import Image
img = Image.open('$pngIcon')
sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
img.convert('RGBA').save('$icoIcon', format='ICO', sizes=sizes)
print('ICO file created successfully')
"@
    }
}

# Determine which icon file to use
$iconFile = if (Test-Path $icoIcon) { $icoIcon } else { $pngIcon }
Write-Host "Using icon: $iconFile" -ForegroundColor Cyan

# Qt plugins to remove
$QT_PLUGINS_TO_REMOVE = @(
    "sqldrivers", "bearer", "networkinformation", "qmltooling",
    "designer", "generic", "multimedia", "position", "sensors",
    "texttospeech", "virtualkeyboard", "wayland-decoration-client",
    "wayland-graphics-integration-client", "wayland-shell-integration",
    "sceneparsers", "renderers", "geometryloaders", "qmllint"
)

# Matplotlib backends to remove
$MPL_BACKENDS_TO_REMOVE = @(
    "backend_gtk3", "backend_gtk3agg", "backend_gtk3cairo",
    "backend_gtk4", "backend_gtk4agg", "backend_gtk4cairo",
    "backend_tkagg", "backend_tkcairo",
    "backend_wx", "backend_wxagg", "backend_wxcairo",
    "backend_webagg", "backend_nbagg", "backend_pgf", "backend_cairo",
    "backend_macosx", "_backend_tk"
)

# Matplotlib styles to keep
$MPL_STYLES_TO_KEEP = @(
    "classic.mplstyle", "default.mplstyle", "fast.mplstyle",
    "_classic_test_patch.mplstyle"
)

Write-Host "Building DVK GUI with Nuitka (optimized)..." -ForegroundColor Cyan

# Find matplotlib mpl-data path
$mplDataPath = python -c "import matplotlib; import os; print(os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data'))"
Write-Host "Matplotlib mpl-data path: $mplDataPath" -ForegroundColor Cyan

# Find ultraplot data path from site-packages
$ultraplotPath = python -c "import ultraplot; import os; print(os.path.dirname(ultraplot.__file__))"
Write-Host "Ultraplot path: $ultraplotPath" -ForegroundColor Cyan

python -m nuitka `
    --standalone `
    --enable-plugin=pyside6 `
    --include-package-data=matplotlib `
    --include-package-data=ultraplot `
    --include-data-dir="$mplDataPath=matplotlib/mpl-data" `
    --include-data-dir="$ultraplotPath\cmaps=ultraplot/cmaps" `
    --include-data-dir="$ultraplotPath\colors=ultraplot/colors" `
    --include-data-dir="$ultraplotPath\cycles=ultraplot/cycles" `
    --include-data-dir="$ultraplotPath\fonts=ultraplot/fonts" `
    --include-data-dir="icon=icon" `
    --windows-icon-from-ico="$iconFile" `
    --include-package=ultraplot `
    --include-package=ultraplot.internals `
    --include-package=ultraplot.externals `
    --include-package=ultraplot.axes `
    --include-package=openpyxl `
    --include-module=matplotlib.backends.backend_qtagg `
    --include-module=matplotlib.backends.backend_qt `
    --include-module=matplotlib.backends.backend_pdf `
    --include-module=matplotlib.backends.backend_svg `
    --include-module=matplotlib.backends.backend_ps `
    --include-module=matplotlib.backends.backend_agg `
    --include-module=colorsys `
    --nofollow-import-to=scipy `
    --nofollow-import-to=sklearn `
    --nofollow-import-to=pytest `
    --nofollow-import-to=_pytest `
    --nofollow-import-to=hypothesis `
    --nofollow-import-to=IPython `
    --nofollow-import-to=jupyter `
    --nofollow-import-to=notebook `
    --nofollow-import-to=ipykernel `
    --nofollow-import-to=ipywidgets `
    --nofollow-import-to=tkinter `
    --nofollow-import-to=tk `
    --nofollow-import-to=_tkinter `
    --nofollow-import-to=setuptools `
    --nofollow-import-to=pip `
    --nofollow-import-to=sphinx `
    --nofollow-import-to=docutils `
    --nofollow-import-to=PIL.ImageTk `
    --nofollow-import-to=cartopy `
    --nofollow-import-to=shapely `
    --nofollow-import-to=netCDF4 `
    --nofollow-import-to=basemap `
    --nofollow-import-to=matplotlib.backends.backend_tkagg `
    --nofollow-import-to=matplotlib.backends.backend_gtk3 `
    --nofollow-import-to=matplotlib.backends.backend_gtk4 `
    --nofollow-import-to=matplotlib.backends.backend_wx `
    --nofollow-import-to=matplotlib.backends.backend_webagg `
    --nofollow-import-to=matplotlib.backends.backend_nbagg `
    --nofollow-import-to=matplotlib.backends.backend_macosx `
    --nofollow-import-to=matplotlib.backends.backend_cairo `
    --nofollow-import-to=matplotlib.backends._backend_tk `
    --nofollow-import-to=tornado `
    --nofollow-import-to=wx `
    --nofollow-import-to=gi `
    --nofollow-import-to=cairo `
    --nofollow-import-to=numpy.distutils `
    --nofollow-import-to=numpy.f2py `
    --nofollow-import-to=numpy.testing `
    --nofollow-import-to=pandas.tests `
    --nofollow-import-to=sqlalchemy `
    --nofollow-import-to=psycopg2 `
    --nofollow-import-to=pymysql `
    --nofollow-import-to=pyarrow `
    --nofollow-import-to=tables `
    --nofollow-import-to=h5py `
    --nofollow-import-to=lxml `
    --nofollow-import-to=bs4 `
    --include-package=xlrd `
    --nofollow-import-to=xlwt `
    --nofollow-import-to=jinja2 `
    --nofollow-import-to=cython `
    --nofollow-import-to=distutils `
    --nofollow-import-to=unittest `
    --nofollow-import-to=nose `
    --nofollow-import-to=coverage `
    --nofollow-import-to=dask `
    --nofollow-import-to=bokeh `
    --nofollow-import-to=xarray `
    --nofollow-import-to=cftime `
    --nofollow-import-to=numba `
    --nofollow-import-to=adjustText `
    --nofollow-import-to=PyQt5 `
    --nofollow-import-to=PyQt6 `
    --nofollow-import-to=test `
    --nofollow-import-to=tests `
    --windows-console-mode=disable `
    --output-dir=$OUTPUT_DIR `
    --output-filename=$APP_NAME `
    $ENTRY_POINT
if ($LASTEXITCODE -ne 0) {
    Write-Host "Build failed!" -ForegroundColor Red
    exit 1
}

Write-Host "Build complete: $OUTPUT_DIR\app.dist\" -ForegroundColor Green
python -c "from pathlib import Path; from src import __version__; Path(r'$OUTPUT_DIR\app.dist\DVK_VERSION').write_text(__version__, encoding='ascii')"
if ($LASTEXITCODE -ne 0) { throw "Could not write the application version." }

# Fix matplotlibrc
Write-Host "Fixing matplotlibrc configuration..." -ForegroundColor Cyan
$mplRcPath = "$OUTPUT_DIR\app.dist\matplotlib\mpl-data\matplotlibrc"
$srcMplRc = python -c "import matplotlib; import os; print(os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data', 'matplotlibrc'))"

if ((Test-Path $mplRcPath) -and (Test-Path $srcMplRc)) {
    Copy-Item -Path $srcMplRc -Destination $mplRcPath -Force
    Write-Host "  Replaced with complete matplotlibrc from source" -ForegroundColor Yellow
}

# Qt plugin pruning
if ($PRUNE_QT) {
    Write-Host "Pruning unnecessary Qt plugins..." -ForegroundColor Cyan
    $pluginsPath = "$OUTPUT_DIR\app.dist\PySide6\plugins"
    
    if (Test-Path $pluginsPath) {
        foreach ($plugin in $QT_PLUGINS_TO_REMOVE) {
            $pluginPath = Join-Path $pluginsPath $plugin
            if (Test-Path $pluginPath) {
                Remove-Item -Path $pluginPath -Recurse -Force
                Write-Host "  Removed: $plugin" -ForegroundColor Yellow
            }
        }
    }
}

# Matplotlib backend pruning
if ($PRUNE_MATPLOTLIB) {
    Write-Host "Pruning unused matplotlib backends..." -ForegroundColor Cyan
    $mplBackendsPath = "$OUTPUT_DIR\app.dist\matplotlib\backends"
    
    if (Test-Path $mplBackendsPath) {
        foreach ($backend in $MPL_BACKENDS_TO_REMOVE) {
            Get-ChildItem -Path $mplBackendsPath -Filter "$backend*" -ErrorAction SilentlyContinue | ForEach-Object {
                Remove-Item -Path $_.FullName -Force
                Write-Host "  Removed: $($_.Name)" -ForegroundColor Yellow
            }
        }
    }
}

# Remove matplotlib sample_data
if ($PRUNE_SAMPLE_DATA) {
    Write-Host "Removing matplotlib sample_data..." -ForegroundColor Cyan
    $sampleDataPath = "$OUTPUT_DIR\app.dist\matplotlib\mpl-data\sample_data"
    if (Test-Path $sampleDataPath) {
        Remove-Item -Path $sampleDataPath -Recurse -Force
        Write-Host "  Removed sample_data folder" -ForegroundColor Yellow
    }
}

# Remove unnecessary locale files
Write-Host "Pruning unnecessary locale files..." -ForegroundColor Cyan
$localePaths = @(
    "$OUTPUT_DIR\app.dist\PySide6\translations",
    "$OUTPUT_DIR\app.dist\matplotlib\mpl-data\locale"
)

foreach ($localePath in $localePaths) {
    if (Test-Path $localePath) {
        Get-ChildItem -Path $localePath -Directory -ErrorAction SilentlyContinue | Where-Object {
            $_.Name -notmatch "^(en|zh|C)$"
        } | ForEach-Object {
            Remove-Item -Path $_.FullName -Recurse -Force
            Write-Host "  Removed locale: $($_.Name)" -ForegroundColor Yellow
        }
    }
}

# Matplotlib style pruning
if ($PRUNE_MPL_STYLES) {
    Write-Host "Pruning unused matplotlib style files..." -ForegroundColor Cyan
    $stylelibPath = "$OUTPUT_DIR\app.dist\matplotlib\mpl-data\stylelib"
    
    if (Test-Path $stylelibPath) {
        Get-ChildItem -Path $stylelibPath -Filter "*.mplstyle" -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -notin $MPL_STYLES_TO_KEEP) {
                Remove-Item -Path $_.FullName -Force
                Write-Host "  Removed style: $($_.Name)" -ForegroundColor Yellow
            }
        }
    }
}

# Remove ultraplot tests and demos
if ($PRUNE_ULTRAPLOT) {
    Write-Host "Pruning ultraplot unnecessary files..." -ForegroundColor Cyan
    
    $ultraplotTestsPath = "$OUTPUT_DIR\app.dist\ultraplot\tests"
    if (Test-Path $ultraplotTestsPath) {
        Remove-Item -Path $ultraplotTestsPath -Recurse -Force
        Write-Host "  Removed ultraplot/tests" -ForegroundColor Yellow
    }
    
    $ultraplotDemosPath = "$OUTPUT_DIR\app.dist\ultraplot\demos.py"
    if (Test-Path $ultraplotDemosPath) {
        Remove-Item -Path $ultraplotDemosPath -Force
        Write-Host "  Removed ultraplot/demos.py" -ForegroundColor Yellow
    }
    
    # Remove unnecessary font files (keep minimal set)
    $ultraplotFontsPath = "$OUTPUT_DIR\app.dist\ultraplot\fonts"
    if (Test-Path $ultraplotFontsPath) {
        $fontsToKeep = @(
            "FiraSans-Regular.ttf", "FiraSans-Bold.ttf",
            "NotoSans-Regular.ttf", "NotoSans-Bold.ttf",
            "LICENSE_*.txt"
        )
        
        Get-ChildItem -Path $ultraplotFontsPath -File -ErrorAction SilentlyContinue | ForEach-Object {
            $keep = $false
            foreach ($pattern in $fontsToKeep) {
                if ($_.Name -like $pattern) {
                    $keep = $true
                    break
                }
            }
            if (-not $keep) {
                Remove-Item -Path $_.FullName -Force
                Write-Host "  Removed font: $($_.Name)" -ForegroundColor Yellow
            }
        }
    }
}

# Remove __pycache__ directories
Write-Host "Removing __pycache__ directories..." -ForegroundColor Cyan
Get-ChildItem -Path "$OUTPUT_DIR\app.dist" -Directory -Recurse -Filter "__pycache__" -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -Path $_.FullName -Recurse -Force
}

# Remove .pyc and .pyi files
Write-Host "Removing .pyc and .pyi files..." -ForegroundColor Cyan
Get-ChildItem -Path "$OUTPUT_DIR\app.dist" -File -Recurse -Include "*.pyc", "*.pyi" -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -Path $_.FullName -Force
}

# UltraPlot discovers public names by parsing __all__ in its source files.
# Keep those declarations available alongside the compiled modules.
$plotDist = "$OUTPUT_DIR\app.dist\ultraplot"
Get-ChildItem $ultraplotPath -File -Filter "*.py" |
    Where-Object { $_.Name -notlike "_*" -and $_.Name -notin @("mcp.py", "demos.py") } |
    Copy-Item -Destination $plotDist
foreach ($package in @("axes", "internals", "externals")) {
    New-Item -ItemType Directory -Force "$plotDist\$package" | Out-Null
    Copy-Item "$ultraplotPath\$package\__init__.py" "$plotDist\$package"
}

Write-Host "Build optimization complete!" -ForegroundColor Green

# Calculate and display final size
$distPath = "$OUTPUT_DIR\app.dist"
if (Test-Path $distPath) {
    $size = (Get-ChildItem -Path $distPath -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB
    Write-Host "Final distribution size: $([math]::Round($size, 2)) MB" -ForegroundColor Cyan
}
