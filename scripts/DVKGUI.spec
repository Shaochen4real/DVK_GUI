# PyInstaller one-folder Windows build. Resolve all inputs relative to this spec.
from pathlib import Path
import re

from PyInstaller.utils.hooks import collect_all, copy_metadata
from PyInstaller.utils.win32 import versioninfo as vi

root = Path(SPECPATH).parent
config = (root / "installer.iss").read_text(encoding="utf-8-sig")
defines = dict(re.findall(r'^#define (MyApp\w+) "([^"]*)"', config, re.M))
version = defines["MyAppVersion"]
numbers = [int(n) for n in re.findall(r"\d+", version)]
numeric = tuple((numbers + [0] * 4)[:4])
fields = {
    "CompanyName": defines["MyAppPublisher"],
    "FileDescription": defines["MyAppName"],
    "ProductName": defines["MyAppName"],
    "OriginalFilename": defines["MyAppExeName"],
    "FileVersion": version,
    "ProductVersion": version,
}
metadata = vi.VSVersionInfo(
    ffi=vi.FixedFileInfo(filevers=numeric, prodvers=numeric),
    kids=[
        vi.StringFileInfo([vi.StringTable("040904B0", [
            vi.StringStruct(key, value) for key, value in fields.items()
        ])]),
        vi.VarFileInfo([vi.VarStruct("Translation", [1033, 1200])]),
    ],
)

datas, binaries, hidden = collect_all("ultraplot")
version_file = Path(workpath) / "DVK_VERSION"
version_file.write_text(version, encoding="ascii")
datas.append((str(version_file), "."))
datas += copy_metadata("ultraplot")
datas += [(str(root / "icon" / f), "icon") for f in (
    "DVKlogo.png", "DVKlogo.ico", "PPMLlogo.png",
)]
hidden += [
    "openpyxl", "xlrd", "matplotlib.backends.backend_qtagg",
    "matplotlib.backends.backend_svg", "matplotlib.backends.backend_pdf",
]
a = Analysis(
    [str(root / "src" / "app.py")],
    pathex=[str(root / "src")],
    binaries=binaries, datas=datas, hiddenimports=hidden,
    excludes=["tkinter", "sklearn", "pytest", "hypothesis", "ultraplot.tests", "ultraplot.mcp"],
)
# Qt's OpenSSL plugin probes DLLs on PATH even when Schannel is available.
# PyInstaller can resolve the two libraries from different installations.
# Keep the Windows TLS backend and leave Python's own lib*-3.dll pair alone.
qt_openssl = {
    "pyside6/plugins/tls/qopensslbackend.dll",
    "libssl-3-x64.dll",
    "libcrypto-3-x64.dll",
}
a.binaries = [
    entry for entry in a.binaries
    if Path(entry[0]).as_posix().lower() not in qt_openssl
]
if not any(Path(dest).name.lower() == "qschannelbackend.dll" for dest, _, _ in a.binaries):
    raise RuntimeError("Qt Schannel is required for Windows update checks")

exe = EXE(
    PYZ(a.pure), a.scripts, [], exclude_binaries=True, name="DVKGUI",
    console=False, upx=False, version=metadata, icon=str(root / "icon" / "DVKlogo.ico"),
)
COLLECT(exe, a.binaries, a.datas, upx=False, name="DVKGUI")
