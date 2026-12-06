# Run from any directory. The version and installer name come from installer.iss.
[CmdletBinding()]
param(
    [string]$Python,
    [string]$ISCC,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$oldPath = $env:PYTHONPATH
$oldMpl = $env:MPLCONFIGDIR
$oldCache = $env:PYINSTALLER_CONFIG_DIR
Push-Location $root
try {
    $config = Get-Content -LiteralPath 'installer.iss' -Raw
    if ($config -notmatch '(?m)^#define MyAppVersion "([0-9]+(?:\.[0-9]+){1,3}(?:-[A-Za-z0-9.-]+)?)"') {
        throw 'Set MyAppVersion in installer.iss, for example 1.1.0-test.4.'
    }
    $version = $Matches[1]
    $filename = "DVK_GUI_Setup_${version}_x64.exe"
    $output = Join-Path $root "dist\$filename"
    if ((Test-Path -LiteralPath $output) -and !$Force) {
        throw "$output already exists. Change MyAppVersion or specify -Force to replace it."
    }

    if (!$Python) {
        $Python = @('.venv\Scripts\python.exe', 'venv\Scripts\python.exe') |
            Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (!$Python) { $Python = 'python.exe' }
    }
    $Python = (Get-Command $Python -CommandType Application -ErrorAction Stop).Source
    $localTools = Join-Path $root '.pytest_cache\win-test-build'
    if (!$ISCC) {
        $cmd = Get-Command ISCC.exe -CommandType Application -ErrorAction SilentlyContinue
        if ($cmd) { $ISCC = $cmd.Source }
        else {
            $ISCC = @(
                "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
                "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
                "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
                "$localTools\Inno\ISCC.exe"
            ) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
        }
    }
    if (!$ISCC) { throw 'Install Inno Setup 6 or pass -ISCC with the path to ISCC.exe.' }
    $ISCC = (Get-Command $ISCC -CommandType Application -ErrorAction Stop).Source
    & $Python -c "import importlib.util,sys; sys.exit(importlib.util.find_spec('PyInstaller') is None)"
    if ($LASTEXITCODE -ne 0 -and (Test-Path "$localTools\tools\PyInstaller")) {
        $env:PYTHONPATH = "$localTools\tools;$oldPath"
    }

    $tag = [guid]::NewGuid().ToString('N').Substring(0,8)
    $stage = (New-Item -ItemType Directory -Force -Path "dist\dvk\$version-$tag").FullName
    $env:MPLCONFIGDIR = "$stage\mpl"
    $env:PYINSTALLER_CONFIG_DIR = "$stage\cache"
    Write-Host "Python: $Python"
    Write-Host "Inno Setup: $ISCC"
    Write-Host "Build directory: $stage"

    $prepare = @'
import struct
import sys
if struct.calcsize('P') != 8 or 'amd64' not in sys.version.lower():
    raise SystemExit('Use Windows x64 Python.')
import PyInstaller, PySide6, matplotlib, numpy, pandas, openpyxl, xlrd, ultraplot
from PIL import Image
with Image.open('icon/DVKlogo.png') as image:
    if image.width != image.height:
        raise SystemExit('Use a square DVKlogo.png.')
    sizes = [(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)]
    image.convert('RGBA').save('icon/DVKlogo.ico', format='ICO', sizes=sizes)
'@
    & $Python -c $prepare
    if ($LASTEXITCODE) { throw 'Check the Python environment, dependencies and icon/DVKlogo.png.' }

    & $Python -m PyInstaller --distpath $stage --workpath "$stage\work" 'scripts\DVKGUI.spec'
    if ($LASTEXITCODE) { throw 'PyInstaller failed.' }
    $app = "$stage\DVKGUI"
    if (!(Test-Path "$app\DVKGUI.exe")) { throw 'DVKGUI.exe was not generated.' }

    # Compile beside the standalone build. Publish only a completed installer.
    & $ISCC /Q "/DAppSource=$app" "/O$stage" 'installer.iss'
    if ($LASTEXITCODE) { throw 'Inno Setup failed.' }
    [IO.File]::Copy("$stage\$filename", $output, $Force.IsPresent)
    Write-Host "Standalone: $app\DVKGUI.exe"
    Write-Host "Installer:  $output"
    Write-Host "SHA256:     $((Get-FileHash -LiteralPath $output).Hash)"
}
finally {
    $env:PYTHONPATH = $oldPath
    $env:MPLCONFIGDIR = $oldMpl
    $env:PYINSTALLER_CONFIG_DIR = $oldCache
    Pop-Location
}
