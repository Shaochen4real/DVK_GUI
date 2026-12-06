#!/bin/bash
# Nuitka build script for macOS (.app bundle)
# Optimized for minimal size and maximum performance
set -euo pipefail

# Navigate to project root
cd "$(dirname "$0")/.."
PROJECT_ROOT="$(pwd)"

# Configuration variables
APP_NAME="DVK GUI"
ENTRY_POINT="src/app.py"
FINAL_OUTPUT_DIR="dist"
BUILD_ROOT="${MACOS_BUILD_ROOT:-/tmp/dvk_gui_nuitka_build}"
OUTPUT_DIR="$BUILD_ROOT/output"
SIGN_IDENTITY="${MACOS_SIGN_IDENTITY:--}"
ENTITLEMENTS_FILE="${MACOS_ENTITLEMENTS_FILE:-}"
PRUNE_QT=true
PRUNE_MATPLOTLIB=true
PRUNE_MPL_STYLES=true
PRUNE_ULTRAPLOT=true
PRUNE_SAMPLE_DATA=true

log_info() {
    echo -e "\033[36m$1\033[0m"
}

log_warn() {
    echo -e "\033[33m$1\033[0m"
}

log_success() {
    echo -e "\033[32m$1\033[0m"
}

log_error() {
    echo -e "\033[31m$1\033[0m"
}

clear_macos_metadata() {
    local target="$1"

    if [ ! -e "$target" ]; then
        return 0
    fi

    if command -v xattr >/dev/null 2>&1; then
        xattr -cr "$target" 2>/dev/null || true
    fi

    if [ -d "$target" ]; then
        find "$target" -name ".DS_Store" -type f -delete 2>/dev/null || true
        find "$target" -name "._*" -type f -delete 2>/dev/null || true
    fi
}

codesign_app() {
    local app_bundle="$1"
    local -a sign_cmd

    clear_macos_metadata "$app_bundle"

    sign_cmd=(codesign --force --deep --timestamp --sign "$SIGN_IDENTITY")
    if [ -n "$ENTITLEMENTS_FILE" ] && [ -f "$ENTITLEMENTS_FILE" ]; then
        sign_cmd+=(--entitlements "$ENTITLEMENTS_FILE")
    fi
    sign_cmd+=("$app_bundle")

    log_info "Signing app bundle with identity: $SIGN_IDENTITY"
    "${sign_cmd[@]}"

    log_info "Verifying code signature..."
    codesign --verify --deep --strict --verbose=2 "$app_bundle"
    spctl --assess --type execute --verbose=2 "$app_bundle" || true
}

# Icon handling - convert PNG to ICNS for macOS if needed
PNG_ICON="icon/DVKlogo.png"
ICNS_ICON="icon/DVKlogo.icns"

if [ -f "$PNG_ICON" ]; then
    if [ ! -f "$ICNS_ICON" ] || [ "$PNG_ICON" -nt "$ICNS_ICON" ]; then
        log_info "Converting PNG icon to ICNS format..."
        # Create temporary iconset directory
        ICONSET_DIR="icon/DVKlogo.iconset"
        mkdir -p "$ICONSET_DIR"
        sips -z 16 16     "$PNG_ICON" --out "$ICONSET_DIR/icon_16x16.png"      > /dev/null 2>&1
        sips -z 32 32     "$PNG_ICON" --out "$ICONSET_DIR/icon_16x16@2x.png"   > /dev/null 2>&1
        sips -z 32 32     "$PNG_ICON" --out "$ICONSET_DIR/icon_32x32.png"      > /dev/null 2>&1
        sips -z 64 64     "$PNG_ICON" --out "$ICONSET_DIR/icon_32x32@2x.png"   > /dev/null 2>&1
        sips -z 128 128   "$PNG_ICON" --out "$ICONSET_DIR/icon_128x128.png"    > /dev/null 2>&1
        sips -z 256 256   "$PNG_ICON" --out "$ICONSET_DIR/icon_128x128@2x.png" > /dev/null 2>&1
        sips -z 256 256   "$PNG_ICON" --out "$ICONSET_DIR/icon_256x256.png"    > /dev/null 2>&1
        sips -z 512 512   "$PNG_ICON" --out "$ICONSET_DIR/icon_256x256@2x.png" > /dev/null 2>&1
        sips -z 512 512   "$PNG_ICON" --out "$ICONSET_DIR/icon_512x512.png"    > /dev/null 2>&1
        sips -z 1024 1024 "$PNG_ICON" --out "$ICONSET_DIR/icon_512x512@2x.png" > /dev/null 2>&1
        iconutil -c icns "$ICONSET_DIR" -o "$ICNS_ICON"
        rm -rf "$ICONSET_DIR"
        log_success "ICNS file created successfully"
    fi
fi

# Determine which icon file to use
if [ -f "$ICNS_ICON" ]; then
    ICON_FILE="$ICNS_ICON"
else
    ICON_FILE="$PNG_ICON"
fi
log_info "Using icon: $ICON_FILE"
clear_macos_metadata "$ICON_FILE"

# Qt plugins to remove
QT_PLUGINS_TO_REMOVE=(
    "sqldrivers" "bearer" "networkinformation" "qmltooling"
    "designer" "generic" "multimedia" "position" "sensors"
    "texttospeech" "virtualkeyboard" "wayland-decoration-client"
    "wayland-graphics-integration-client" "wayland-shell-integration"
    "sceneparsers" "renderers" "geometryloaders" "qmllint"
)

# Matplotlib backends to remove (macOS keeps backend_macosx)
MPL_BACKENDS_TO_REMOVE=(
    "backend_gtk3" "backend_gtk3agg" "backend_gtk3cairo"
    "backend_gtk4" "backend_gtk4agg" "backend_gtk4cairo"
    "backend_tkagg" "backend_tkcairo"
    "backend_wx" "backend_wxagg" "backend_wxcairo"
    "backend_webagg" "backend_nbagg" "backend_pgf" "backend_cairo"
    "_backend_tk"
)

# Matplotlib styles to keep
MPL_STYLES_TO_KEEP=(
    "classic.mplstyle" "default.mplstyle" "fast.mplstyle"
    "_classic_test_patch.mplstyle"
)

log_info "Preparing macOS build workspace..."
mkdir -p "$BUILD_ROOT" "$FINAL_OUTPUT_DIR"
rm -rf "$OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"
find "$FINAL_OUTPUT_DIR" -maxdepth 1 -name "*.app" -type d -exec rm -rf {} + 2>/dev/null || true
find "$FINAL_OUTPUT_DIR" -maxdepth 1 -name "*.dist" -type d -exec rm -rf {} + 2>/dev/null || true
find "$FINAL_OUTPUT_DIR" -maxdepth 1 -name "*.build" -type d -exec rm -rf {} + 2>/dev/null || true
clear_macos_metadata "$BUILD_ROOT"
clear_macos_metadata "$FINAL_OUTPUT_DIR"
log_info "Project root: $PROJECT_ROOT"
log_info "Temporary build root: $BUILD_ROOT"

log_info "Building DVK GUI with Nuitka for macOS (.app)..."

# Find matplotlib mpl-data path
MPL_DATA_PATH=$(python3 -c "import matplotlib; import os; print(os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data'))")
log_info "Matplotlib mpl-data path: $MPL_DATA_PATH"

# Find ultraplot data path
ULTRAPLOT_PATH=$(python3 -c "import ultraplot; import os; print(os.path.dirname(ultraplot.__file__))")
log_info "Ultraplot path: $ULTRAPLOT_PATH"

# Create patched ultraplot __init__.py
log_info "Creating patched ultraplot __init__.py..."

PATCHED_ULTRAPLOT_INIT='#!/usr/bin/env python3
name = "ultraplot"
try:
    from ._version import __version__
except ImportError:
    __version__ = "unknown"
version = __version__
from . import internals, externals
from .internals.benchmarks import _benchmark
with _benchmark("pyplot"):
    from matplotlib import pyplot
with _benchmark("config"):
    from .config import *
with _benchmark("proj"):
    from .proj import *
with _benchmark("utils"):
    from .utils import *
with _benchmark("colors"):
    from .colors import *
with _benchmark("ticker"):
    from .ticker import *
with _benchmark("scale"):
    from .scale import *
with _benchmark("axes"):
    from .axes import *
with _benchmark("gridspec"):
    from .gridspec import *
with _benchmark("figure"):
    from .figure import *
with _benchmark("constructor"):
    from .constructor import *
with _benchmark("ui"):
    from .ui import *
from . import proj as crs
from .constructor import NORMS, LOCATORS, FORMATTERS, SCALES, PROJS
_globals = globals()
for _src in (NORMS, LOCATORS, FORMATTERS, SCALES, PROJS):
    for _key, _cls in _src.items():
        if isinstance(_cls, type):
            _globals[_cls.__name__] = _cls
from .config import register_cmaps, register_cycles, register_colors, register_fonts
with _benchmark("cmaps"):
    register_cmaps(default=True)
with _benchmark("cycles"):
    register_cycles(default=True)
with _benchmark("colors"):
    register_colors(default=True)
with _benchmark("fonts"):
    register_fonts(default=True)
from .config import rc
from .internals import rcsetup, warnings
rcsetup.VALIDATE_REGISTERED_CMAPS = True
for _key in ("cycle", "cmap.sequential", "cmap.diverging", "cmap.cyclic", "cmap.qualitative"):
    try:
        rc[_key] = rc[_key]
    except ValueError as err:
        warnings._warn_ultraplot(f"Invalid user rc file setting: {err}")
        rc[_key] = "Greys"
from .config import rc_ultraplot, rc_matplotlib
rcsetup.VALIDATE_REGISTERED_COLORS = True
for _src in (rc_ultraplot, rc_matplotlib):
    for _key in _src:
        if "color" not in _key:
            continue
        try:
            _src[_key] = _src[_key]
        except ValueError as err:
            warnings._warn_ultraplot(f"Invalid user rc file setting: {err}")
            _src[_key] = "black"
from .colors import _cmap_database as colormaps
'

# Create temp directory and backup original
TEMP_ULTRAPLOT_DIR="temp_ultraplot_patch"
rm -rf "$TEMP_ULTRAPLOT_DIR"
mkdir -p "$TEMP_ULTRAPLOT_DIR"

ORIGINAL_ULTRAPLOT_INIT="$ULTRAPLOT_PATH/__init__.py"
BACKUP_ULTRAPLOT_INIT="$TEMP_ULTRAPLOT_DIR/__init__.py.backup"
cp "$ORIGINAL_ULTRAPLOT_INIT" "$BACKUP_ULTRAPLOT_INIT"
log_warn "  Backed up original ultraplot/__init__.py"

echo "$PATCHED_ULTRAPLOT_INIT" > "$ORIGINAL_ULTRAPLOT_INIT"
log_warn "  Replaced ultraplot/__init__.py with patched version"

# Function to restore ultraplot on exit
restore_ultraplot() {
    if [ -f "$BACKUP_ULTRAPLOT_INIT" ]; then
        cp "$BACKUP_ULTRAPLOT_INIT" "$ORIGINAL_ULTRAPLOT_INIT"
        log_info "Restored original ultraplot/__init__.py"
    fi
    rm -rf "$TEMP_ULTRAPLOT_DIR"
}
trap restore_ultraplot EXIT

python3 -m nuitka \
    --standalone \
    --macos-create-app-bundle \
    --macos-app-icon="$ICON_FILE" \
    --macos-app-name="$APP_NAME" \
    --enable-plugin=pyside6 \
    --include-package-data=matplotlib \
    --include-package-data=ultraplot \
    --include-data-dir="$MPL_DATA_PATH=matplotlib/mpl-data" \
    --include-data-dir="$ULTRAPLOT_PATH/cmaps=ultraplot/cmaps" \
    --include-data-dir="$ULTRAPLOT_PATH/colors=ultraplot/colors" \
    --include-data-dir="$ULTRAPLOT_PATH/cycles=ultraplot/cycles" \
    --include-data-dir="$ULTRAPLOT_PATH/fonts=ultraplot/fonts" \
    --include-data-dir="icon=icon" \
    --include-package=ultraplot \
    --include-package=ultraplot.internals \
    --include-package=ultraplot.externals \
    --include-package=ultraplot.axes \
    --include-package=openpyxl \
    --include-package=xlrd \
    --include-module=matplotlib.backends.backend_qtagg \
    --include-module=matplotlib.backends.backend_qt \
    --include-module=matplotlib.backends.backend_pdf \
    --include-module=matplotlib.backends.backend_svg \
    --include-module=matplotlib.backends.backend_ps \
    --include-module=matplotlib.backends.backend_agg \
    --include-module=colorsys \
    --nofollow-import-to=scipy \
    --nofollow-import-to=sklearn \
    --nofollow-import-to=pytest \
    --nofollow-import-to=_pytest \
    --nofollow-import-to=hypothesis \
    --nofollow-import-to=IPython \
    --nofollow-import-to=jupyter \
    --nofollow-import-to=notebook \
    --nofollow-import-to=ipykernel \
    --nofollow-import-to=ipywidgets \
    --nofollow-import-to=tkinter \
    --nofollow-import-to=tk \
    --nofollow-import-to=_tkinter \
    --nofollow-import-to=setuptools \
    --nofollow-import-to=pip \
    --nofollow-import-to=sphinx \
    --nofollow-import-to=docutils \
    --nofollow-import-to=PIL.ImageTk \
    --nofollow-import-to=cartopy \
    --nofollow-import-to=shapely \
    --nofollow-import-to=netCDF4 \
    --nofollow-import-to=basemap \
    --nofollow-import-to=matplotlib.backends.backend_tkagg \
    --nofollow-import-to=matplotlib.backends.backend_gtk3 \
    --nofollow-import-to=matplotlib.backends.backend_gtk4 \
    --nofollow-import-to=matplotlib.backends.backend_wx \
    --nofollow-import-to=matplotlib.backends.backend_webagg \
    --nofollow-import-to=matplotlib.backends.backend_nbagg \
    --nofollow-import-to=matplotlib.backends.backend_cairo \
    --nofollow-import-to=matplotlib.backends._backend_tk \
    --nofollow-import-to=tornado \
    --nofollow-import-to=wx \
    --nofollow-import-to=gi \
    --nofollow-import-to=cairo \
    --nofollow-import-to=numpy.distutils \
    --nofollow-import-to=numpy.f2py \
    --nofollow-import-to=numpy.testing \
    --nofollow-import-to=pandas.tests \
    --nofollow-import-to=sqlalchemy \
    --nofollow-import-to=psycopg2 \
    --nofollow-import-to=pymysql \
    --nofollow-import-to=pyarrow \
    --nofollow-import-to=tables \
    --nofollow-import-to=h5py \
    --nofollow-import-to=lxml \
    --nofollow-import-to=bs4 \
    --nofollow-import-to=xlwt \
    --nofollow-import-to=jinja2 \
    --nofollow-import-to=cython \
    --nofollow-import-to=distutils \
    --nofollow-import-to=unittest \
    --nofollow-import-to=nose \
    --nofollow-import-to=coverage \
    --nofollow-import-to=dask \
    --nofollow-import-to=bokeh \
    --nofollow-import-to=xarray \
    --nofollow-import-to=cftime \
    --nofollow-import-to=numba \
    --nofollow-import-to=adjustText \
    --nofollow-import-to=PyQt5 \
    --nofollow-import-to=PyQt6 \
    --nofollow-import-to=test \
    --nofollow-import-to=tests \
    --output-dir="$OUTPUT_DIR" \
    --output-filename="$APP_NAME" \
    "$ENTRY_POINT"

# Locate the .app bundle - Nuitka creates it in the output directory
APP_BUNDLE=$(find "$OUTPUT_DIR" -name "*.app" -maxdepth 2 -type d | head -1)
if [ -z "$APP_BUNDLE" ]; then
    log_error "Could not find .app bundle in $OUTPUT_DIR"
    exit 1
fi

# The actual binary content is inside the .app/Contents/MacOS/ directory
APP_DIST="$APP_BUNDLE/Contents/MacOS"
python3 -c 'from src import __version__; print(__version__)' > "$APP_DIST/DVK_VERSION"
log_success "Build complete: $APP_BUNDLE"

# Fix matplotlibrc
log_info "Fixing matplotlibrc configuration..."
MPL_RC_PATH="$APP_DIST/matplotlib/mpl-data/matplotlibrc"
SRC_MPL_RC=$(python3 -c "import matplotlib; import os; print(os.path.join(os.path.dirname(matplotlib.__file__), 'mpl-data', 'matplotlibrc'))")

if [ -f "$MPL_RC_PATH" ] && [ -f "$SRC_MPL_RC" ]; then
    cp "$SRC_MPL_RC" "$MPL_RC_PATH"
    log_warn "  Replaced with complete matplotlibrc from source"
fi

# Qt plugin pruning
if $PRUNE_QT; then
    log_info "Pruning unnecessary Qt plugins..."
    PLUGINS_PATH="$APP_DIST/PySide6/Qt/plugins"
    # Also check alternative plugin location
    if [ ! -d "$PLUGINS_PATH" ]; then
        PLUGINS_PATH="$APP_DIST/PySide6/plugins"
    fi

    if [ -d "$PLUGINS_PATH" ]; then
        for plugin in "${QT_PLUGINS_TO_REMOVE[@]}"; do
            PLUGIN_PATH="$PLUGINS_PATH/$plugin"
            if [ -d "$PLUGIN_PATH" ]; then
                rm -rf "$PLUGIN_PATH"
                log_warn "  Removed: $plugin"
            fi
        done
    fi
fi

# Matplotlib backend pruning
if $PRUNE_MATPLOTLIB; then
    log_info "Pruning unused matplotlib backends..."
    MPL_BACKENDS_PATH="$APP_DIST/matplotlib/backends"

    if [ -d "$MPL_BACKENDS_PATH" ]; then
        for backend in "${MPL_BACKENDS_TO_REMOVE[@]}"; do
            find "$MPL_BACKENDS_PATH" -name "${backend}*" -exec rm -f {} \; 2>/dev/null
            # Check if any files were found for logging
            if ls "$MPL_BACKENDS_PATH"/${backend}* 1>/dev/null 2>&1; then
                log_warn "  Removed: ${backend}*"
            fi
        done
    fi
fi

# Remove matplotlib sample_data
if $PRUNE_SAMPLE_DATA; then
    log_info "Removing matplotlib sample_data..."
    SAMPLE_DATA_PATH="$APP_DIST/matplotlib/mpl-data/sample_data"
    if [ -d "$SAMPLE_DATA_PATH" ]; then
        rm -rf "$SAMPLE_DATA_PATH"
        log_warn "  Removed sample_data folder"
    fi
fi

# Remove unnecessary locale files
log_info "Pruning unnecessary locale files..."
LOCALE_PATHS=(
    "$APP_DIST/PySide6/Qt/translations"
    "$APP_DIST/PySide6/translations"
    "$APP_DIST/matplotlib/mpl-data/locale"
)

for LOCALE_PATH in "${LOCALE_PATHS[@]}"; do
    if [ -d "$LOCALE_PATH" ]; then
        find "$LOCALE_PATH" -mindepth 1 -maxdepth 1 -type d | while read dir; do
            dirname=$(basename "$dir")
            if [[ ! "$dirname" =~ ^(en|zh|C)$ ]]; then
                rm -rf "$dir"
                log_warn "  Removed locale: $dirname"
            fi
        done
    fi
done

# Matplotlib style pruning
if $PRUNE_MPL_STYLES; then
    log_info "Pruning unused matplotlib style files..."
    STYLELIB_PATH="$APP_DIST/matplotlib/mpl-data/stylelib"

    if [ -d "$STYLELIB_PATH" ]; then
        find "$STYLELIB_PATH" -name "*.mplstyle" | while read stylefile; do
            filename=$(basename "$stylefile")
            keep=false
            for keep_style in "${MPL_STYLES_TO_KEEP[@]}"; do
                if [ "$filename" = "$keep_style" ]; then
                    keep=true
                    break
                fi
            done
            if ! $keep; then
                rm -f "$stylefile"
                log_warn "  Removed style: $filename"
            fi
        done
    fi
fi

# Remove ultraplot tests and demos
if $PRUNE_ULTRAPLOT; then
    log_info "Pruning ultraplot unnecessary files..."

    ULTRAPLOT_TESTS_PATH="$APP_DIST/ultraplot/tests"
    if [ -d "$ULTRAPLOT_TESTS_PATH" ]; then
        rm -rf "$ULTRAPLOT_TESTS_PATH"
        log_warn "  Removed ultraplot/tests"
    fi

    ULTRAPLOT_DEMOS_PATH="$APP_DIST/ultraplot/demos.py"
    if [ -f "$ULTRAPLOT_DEMOS_PATH" ]; then
        rm -f "$ULTRAPLOT_DEMOS_PATH"
        log_warn "  Removed ultraplot/demos.py"
    fi

    # Remove unnecessary font files (keep minimal set)
    ULTRAPLOT_FONTS_PATH="$APP_DIST/ultraplot/fonts"
    if [ -d "$ULTRAPLOT_FONTS_PATH" ]; then
        FONTS_TO_KEEP="FiraSans-Regular.ttf|FiraSans-Bold.ttf|NotoSans-Regular.ttf|NotoSans-Bold.ttf|LICENSE_"
        find "$ULTRAPLOT_FONTS_PATH" -type f | while read fontfile; do
            filename=$(basename "$fontfile")
            if ! echo "$filename" | grep -qE "$FONTS_TO_KEEP"; then
                rm -f "$fontfile"
                log_warn "  Removed font: $filename"
            fi
        done
    fi
fi

# Remove __pycache__ directories
log_info "Removing __pycache__ directories..."
find "$APP_DIST" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

# Remove .pyc and .pyi files
log_info "Removing .pyc and .pyi files..."
find "$APP_DIST" -type f \( -name "*.pyc" -o -name "*.pyi" \) -delete 2>/dev/null

log_info "Removing macOS extended attributes before signing..."
clear_macos_metadata "$APP_BUNDLE"

if [ -n "$SIGN_IDENTITY" ]; then
    codesign_app "$APP_BUNDLE"
else
    log_warn "Skipping codesign because MACOS_SIGN_IDENTITY is empty."
    log_warn "You can sign later with: MACOS_SIGN_IDENTITY='-' ./scripts/build_mac.sh"
fi

log_success "Build optimization complete!"

# Calculate and display final size
if [ -d "$APP_BUNDLE" ]; then
    SIZE=$(du -sm "$APP_BUNDLE" | cut -f1)
    FINAL_APP_BUNDLE="$FINAL_OUTPUT_DIR/$APP_NAME.app"
    rm -rf "$FINAL_APP_BUNDLE"

    log_info "Copying signed app bundle back to project dist directory..."
    ditto --noextattr --noqtn "$APP_BUNDLE" "$FINAL_APP_BUNDLE"
    clear_macos_metadata "$FINAL_APP_BUNDLE"

    FINAL_SIZE=$(du -sm "$FINAL_APP_BUNDLE" | cut -f1)
    log_info "Temporary .app bundle size: ${SIZE} MB"
    log_info "Final .app bundle size: ${FINAL_SIZE} MB"
    log_info "App location: $FINAL_APP_BUNDLE"
    log_warn "If Desktop/iCloud adds metadata again, move the project out of Desktop or set MACOS_BUILD_ROOT to a local non-synced directory."
fi
