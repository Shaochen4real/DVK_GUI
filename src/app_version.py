"""Read the release version without importing Qt or relying on the working directory."""

from pathlib import Path
import re


def _read_version(directory: Path) -> str:
    # Packagers put the complete version beside this module, including any
    # prerelease suffix omitted from the numeric macOS and Windows metadata.
    marker = directory / "DVK_VERSION"
    try:
        if marker.is_file():
            version = marker.read_text(encoding="utf-8-sig").strip()
        else:
            config = (directory.parent / "installer.iss").read_text(encoding="utf-8-sig")
            match = re.search(r'^#define MyAppVersion "([^"]+)"', config, re.MULTILINE)
            version = match[1] if match else ""
    except (OSError, UnicodeError):
        return "unknown"
    return version if re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}(?:-[A-Za-z0-9.-]+)?", version) else "unknown"


APP_VERSION = _read_version(Path(__file__).resolve().parent)
