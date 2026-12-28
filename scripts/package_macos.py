"""Assemble an offline macOS application from a verified CPython archive and macOS wheels.

Run on macOS or Linux with Python 3.10+ and uv. Use a POSIX filesystem for
the work directory so that executable bits and relative symlinks survive.
"""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^#define MyAppVersion "([^"]+)"', (ROOT / "installer.iss").read_text(), re.M)[1]
RUNTIMES = {
    "arm64": ("aarch64", "36a3944fac60849b70a557f7b3ae6bbe71ffd8776a903b836e9517067de83f65"),
    "x86_64": ("x86_64", "67787e702e1deee0e5b718668371b122ae3df669298890c47a5a1b03874b1607"),
}
LAUNCH = """#!/bin/sh
set -eu
resources=$(CDPATH= cd -P "$(dirname "$0")/../Resources" && pwd)
export QT_API=pyside6
export MPLBACKEND=QtAgg
unset QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH
exec "$resources/python/bin/python3.12" -I -B "$resources/src/app.py" "$@"
"""


def runtime_archive(work, arch):
    target, expected = RUNTIMES[arch]
    name = f"cpython-3.12.16+20261201-{target}-apple-darwin-install_only_stripped.tar.gz"
    archive = work / name
    if not archive.exists():
        url = "https://github.com/astral-sh/python-build-standalone/releases/download/20261201/"
        with urllib.request.urlopen(url + name.replace("+", "%2B"), timeout=180) as src:
            with tempfile.NamedTemporaryFile(dir=work, delete=False) as tmp:
                shutil.copyfileobj(src, tmp)
        Path(tmp.name).replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected CPython archive digest for {archive}")
    return archive


def check_native(path, cpu, target):
    """Check the target slice, deployment target and ARM code signature command."""
    with path.open("rb") as f:
        header = f.read(8)
        if len(header) < 8:
            return False
        magic, count = struct.unpack(">II", header)
        start = 0
        if magic == 0xCAFEBABE and count < 64:
            offsets = {}
            for _ in range(count):
                kind, _, offset, _, _ = struct.unpack(">5I", f.read(20))
                offsets[kind] = offset
            if cpu not in offsets:
                raise ValueError(f"Missing CPU slice in {path}")
            start = offsets[cpu]
        elif magic != 0xCFFAEDFE:
            return False
        f.seek(start)
        magic, kind, _, _, commands, _, _, _ = struct.unpack("<8I", f.read(32))
        if magic != 0xFEEDFACF or kind != cpu:
            raise ValueError(f"Wrong architecture in {path}")
        signed = False
        deployment_found = False
        for _ in range(commands):
            cmd, size = struct.unpack("<II", f.read(8))
            payload = f.read(size - 8)
            if cmd == 0x1D:
                signed = True
            if cmd in (0x24, 0x32):
                if cmd == 0x32 and struct.unpack_from("<I", payload)[0] != 1:
                    raise ValueError(f"Expected a macOS binary: {path}")
                deployment_found = True
                minimum = struct.unpack_from("<I", payload, 4 if cmd == 0x32 else 0)[0]
                if minimum > target << 16:
                    raise ValueError(f"{path} requires macOS version {minimum:#x}")
        if not deployment_found:
            raise ValueError(f"Missing macOS deployment target: {path}")
        if cpu == 0x0100000C and not signed:
            raise ValueError(f"Missing ARM signature command in {path}")
        return True


def validate(app, arch, target):
    contents = app / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    if info.get("LSMinimumSystemVersion") != f"{target}.0":
        raise ValueError("Bundle minimum version differs from the requested target")
    res = contents / "Resources"
    if (res / "src/DVK_VERSION").read_text(encoding="ascii").strip() != VERSION:
        raise ValueError("Bundle version differs from installer.iss")
    site = res / "python/lib/python3.12/site-packages"
    for path in (contents / "MacOS/DVKGUI", res / "python/bin/python3.12"):
        if not os.access(path, os.X_OK):
            raise ValueError(f"Not executable: {path}")
    for path in (res / "src/app.py", res / "icon/DVKlogo.icns", res / "icon/PPMLlogo.png",
                 site / "PySide6/Qt/plugins/platforms/libqcocoa.dylib", site / "ultraplot/__init__.py"):
        if not path.is_file():
            raise FileNotFoundError(path)
    cpu = 0x0100000C if arch == "arm64" else 0x01000007
    checked = 0
    for path in app.rglob("*"):
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(app.resolve()):
                raise ValueError(f"External link: {path}")
        elif path.is_file():
            checked += check_native(path, cpu, target)
    if checked < 10:
        raise ValueError("Missing native libraries")
    print(f"Checked {checked} Mach-O files for {arch}", flush=True)


def assemble(work, arch, minimum):
    target = RUNTIMES[arch][0]
    app = work / arch / "DVK GUI.app"
    if app.exists():
        raise FileExistsError(f"Use a fresh work directory or move the existing bundle: {app}")
    archive = runtime_archive(work, arch)
    packages = Path(tempfile.mkdtemp(prefix=f"wheels-{arch}-", dir=work))
    subprocess.run([
        "uv", "pip", "install", "--python-version", "3.12", "--python-platform",
        target + "-apple-darwin", "--target", str(packages), "--only-binary", ":all:",
        "--link-mode", "copy", "-r", str(ROOT / "scripts/requirements-bundle.txt"),
    ], check=True, env=dict(os.environ, MACOSX_DEPLOYMENT_TARGET=f"{minimum}.0"))
    contents = app / "Contents"
    res = contents / "Resources"
    res.mkdir(parents=True)
    (contents / "MacOS").mkdir()
    with tarfile.open(archive) as tar:
        tar.extractall(res, filter="data")
    site = res / "python/lib/python3.12/site-packages"
    # Qt Widgets does not use these plugins, which require additional Qt modules
    # or external database clients absent from the Essentials distribution.
    optional = {
        "PySide6/Qt": {"qml"},
        "PySide6/Qt/plugins": {"designer", "qmltooling", "sqldrivers"},
        "PySide6/Qt/plugins/imageformats": {"libqpdf.dylib"},
        "PySide6/Qt/plugins/platforminputcontexts": {"libqtvirtualkeyboardplugin.dylib"},
    }

    def exclude(folder, names):
        skipped = shutil.ignore_patterns(".lock", "__pycache__", "*.pyc")(folder, names)
        if minimum == 12:
            skipped.update(optional.get(Path(folder).relative_to(packages).as_posix(), ()))
        return skipped

    shutil.copytree(packages, site, symlinks=True, dirs_exist_ok=True, ignore=exclude)
    (res / "src").mkdir()
    (res / "src/DVK_VERSION").write_text(VERSION, encoding="ascii")
    for source in (ROOT / "src").glob("*.py"):
        shutil.copy2(source, res / "src")
    (res / "icon").mkdir()
    for name in ("DVKlogo.png", "DVKlogo.ico", "DVKlogo.icns", "PPMLlogo.png"):
        shutil.copy2(ROOT / "icon" / name, res / "icon")
    shutil.copy2(res / "icon/DVKlogo.icns", res)
    launcher = contents / "MacOS/DVKGUI"
    launcher.write_text(LAUNCH, encoding="utf-8", newline="\n")
    launcher.chmod(0o755)
    info = dict(CFBundleExecutable="DVKGUI", CFBundleName="DVK GUI", CFBundleDisplayName="DVK GUI",
                CFBundleIdentifier="org.ppml.dvkgui", CFBundlePackageType="APPL",
                CFBundleInfoDictionaryVersion="6.0", CFBundleIconFile="DVKlogo.icns",
                CFBundleVersion=VERSION.split("-")[0], CFBundleShortVersionString=VERSION.split("-")[0],
                LSMinimumSystemVersion=f"{minimum}.0", NSHighResolutionCapable=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    return app


def write_zip(app, output):
    # Archive links as links. Finder's Archive Utility restores their Unix modes.
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(app.rglob("*")):
            name = path.relative_to(app.parent).as_posix()
            if path.is_symlink():
                item = zipfile.ZipInfo(name)
                item.create_system = 3
                item.external_attr = (stat.S_IFLNK | 0o777) << 16
                z.writestr(item, os.readlink(path))
            else:
                z.write(path, name)
    with zipfile.ZipFile(output) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f"Damaged ZIP member: {bad}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=RUNTIMES, default=platform.machine())
    parser.add_argument("--minimum", type=int, choices=(12, 14), default=14,
                        help="Minimum macOS major version (12 for Intel Monterey)")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--existing", action="store_true", help="Validate and package an already assembled bundle")
    args = parser.parse_args()
    if args.minimum == 12 and args.arch != "x86_64":
        parser.error("The Monterey package targets Intel Macs.")
    if args.arch not in RUNTIMES or not hasattr(tarfile, "data_filter"):
        parser.error("Use an up-to-date Python with tarfile.data_filter and select arm64 or x86_64.")
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    app = work / args.arch / "DVK GUI.app" if args.existing else assemble(work, args.arch, args.minimum)
    validate(app, args.arch, args.minimum)
    label = "macOS12" if args.minimum == 12 else "macOS"
    stem = args.output / f"DVK_GUI_{VERSION}_{label}_{args.arch}"
    if sys.platform == "darwin":
        if platform.machine() != args.arch:
            parser.error("Run the native smoke test on the matching Mac architecture.")
        subprocess.run([str(app / "Contents/Resources/python/bin/python3.12"), "-I", "-B",
                        str(ROOT / "scripts/check_bundle.py"), str(app)], check=True)
        with tempfile.TemporaryDirectory(dir=work) as folder:
            shutil.copytree(app, Path(folder) / app.name, symlinks=True)
            (Path(folder) / "Applications").symlink_to("/Applications")
            subprocess.run(["hdiutil", "create", "-volname", "DVK GUI", "-srcfolder", folder,
                            "-format", "UDZO", str(stem) + ".dmg"], check=True)
    write_zip(app, Path(str(stem) + ".zip"))
    print(stem)


if __name__ == "__main__":
    main()

