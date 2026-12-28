"""Build and exercise the Linux x86-64 portable archive and Debian package."""
import argparse
import hashlib
import platform
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^#define MyAppVersion "([^"]+)"', (ROOT / "installer.iss").read_text(), re.M)[1]
URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/20261201/"
       "cpython-3.12.16%2B20261201-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz")
SHA = "9c494efad4224aa6f6ed2e0083ff26abd2a743c6698451fd99758974b453a617"
DEPS = ("libc6 (>= 2.35), libstdc++6, libgl1, libegl1, libglib2.0-0, libdbus-1-3, "
        "libfontconfig1, libx11-xcb1, libxrender1, libxi6, libsm6, libice6, "
        "libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, "
        "libxcb-keysyms1, libxcb-render-util0, libxcb-randr0, libxcb-shape0, "
        "libxcb-sync1, libxcb-xfixes0, libxcb-xkb1, libxcb-shm0, libxcb-render0, "
        "libxcb-xinerama0, libxext6, libxkbcommon0, libfreetype6, libzstd1, zlib1g")
LAUNCH = """#!/bin/sh
set -eu
here=$(dirname "$(readlink -f "$0")")
export QT_API=pyside6 MPLBACKEND=QtAgg
unset QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH
exec "$here/python/bin/python3.12" -I -B "$here/src/app.py" "$@"
"""
DESKTOP = """[Desktop Entry]
Type=Application
Name=DVK GUI
Comment=Analyze paleointensity measurements
Exec=/usr/bin/dvk-gui
Icon=/opt/dvk-gui/icon/DVKlogo.png
Terminal=false
Categories=Education;Science;
"""


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(mode)


def build(work, output, archive):
    if archive is None:
        archive = work / "runtime.tgz"
        urllib.request.urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected CPython archive digest")
    root = work / "deb"
    app = root / "opt/dvk-gui"
    app.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        # The GUI does not use the terminal database or its external aliases.
        members = (m for m in tar if not m.name.startswith("python/share/terminfo"))
        tar.extractall(app, members=members, filter="data")
    site = app / "python/lib/python3.12/site-packages"
    wheels = work / "wheels"
    subprocess.run(["uv", "pip", "install", "--python-version", "3.12", "--target", str(wheels),
                    "--only-binary", ":all:", "--link-mode", "copy", "-r",
                    str(ROOT / "scripts/requirements-bundle.txt")], check=True)
    shutil.copytree(wheels, site, dirs_exist_ok=True, symlinks=True,
                    ignore=shutil.ignore_patterns(".lock", "__pycache__", "*.pyc"))
    for source in [*(ROOT / "src").glob("*.py"), ROOT / "icon/DVKlogo.png",
                   ROOT / "icon/PPMLlogo.png", ROOT / "icon/DVKlogo.ico"]:
        write_target = app / source.relative_to(ROOT)
        write_target.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, write_target)
    write(app / "src/DVK_VERSION", VERSION)
    write(app / "DVKGUI", LAUNCH, 0o755)
    write(app / "README.txt", "Run ./DVKGUI from a graphical Linux session.\n"
          "Required Debian desktop libraries follow.\n" + DEPS + "\n")
    for path in app.rglob("*"):
        if path.is_symlink() and not path.resolve(strict=True).is_relative_to(app):
            raise ValueError(f"External link: {path}")
    plugin = site / "PySide6/Qt/plugins/platforms/libqxcb.so"
    libs = subprocess.check_output(["ldd", plugin], text=True)
    if "not found" in libs:
        raise RuntimeError(libs)
    subprocess.run([str(app / "python/bin/python3.12"), "-I", "-B",
                    str(ROOT / "scripts/check_bundle.py"), str(app)], check=True)
    write(root / "usr/share/applications/org.ppml.dvkgui.desktop", DESKTOP)
    (root / "usr/bin").mkdir()
    (root / "usr/bin/dvk-gui").symlink_to("/opt/dvk-gui/DVKGUI")
    size = sum(p.stat().st_size for p in app.rglob("*") if not p.is_symlink()) // 1024
    write(root / "DEBIAN/control", f"""Package: dvk-gui
Version: {VERSION.replace('-', '~', 1)}
Architecture: amd64
Section: science
Priority: optional
Maintainer: DVK GUI contributors
Installed-Size: {size}
Depends: {DEPS}
Description: Desktop application for paleointensity analysis
 Includes the Python runtime, Qt interface and scientific plotting libraries.
""")
    output.mkdir(parents=True, exist_ok=True)
    stem = output / f"DVK_GUI_{VERSION}_linux_x86_64"
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zgzip", "-z5", "--build",
                    str(root), str(stem) + ".deb"], check=True)
    subprocess.run(["tar", "--owner=0", "--group=0", "--transform=flags=r;s,^dvk-gui,DVK_GUI,",
                    "-czf", str(stem) + ".tar.gz", "-C", str(app.parent), app.name], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--runtime", type=Path, help="Optional cached CPython archive")
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64" or not hasattr(tarfile, "data_filter"):
        parser.error("Use a current Python with tarfile.data_filter on x86-64 Linux.")
    with tempfile.TemporaryDirectory(prefix="dvk-linux-") as folder:
        build(Path(folder), args.output.resolve(), args.runtime)

