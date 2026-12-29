"""Check the latest public DVK GUI release without blocking the Qt event loop."""

import json
import platform
import re
from typing import NamedTuple

from PySide6.QtCore import QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest


REPOSITORY_URL = "https://github.com/Shaochen4real/DVK_GUI"
RELEASES_URL = REPOSITORY_URL + "/releases"
_API_URL = "https://api.github.com/repos/Shaochen4real/DVK_GUI/releases/latest"
_VERSION = re.compile(r"[vV]?([0-9]+)\.([0-9]+)\.([0-9]+)(-[A-Za-z0-9.-]+)?")


class UpdateDetails(NamedTuple):
    notes: str = ""
    package: str = ""
    download_url: str = ""


def _translated_mac():
    # Under Rosetta platform.machine() describes the Intel process, not the CPU.
    import ctypes

    translated = ctypes.c_int()
    size = ctypes.c_size_t(ctypes.sizeof(translated))
    try:
        result = ctypes.CDLL(None).sysctlbyname(
            b"sysctl.proc_translated", ctypes.byref(translated), ctypes.byref(size), None, 0,
        )
    except (AttributeError, OSError):
        return False
    return result == 0 and translated.value == 1


def _packages(version):
    """Yield compatible release filenames in preference order."""
    system = platform.system()
    arch = platform.machine().lower()
    x64 = arch in ("x86_64", "amd64")
    prefix = f"DVK_GUI_{version}_"
    if system == "Windows" and x64:
        yield "Windows x64", f"DVK_GUI_Setup_{version}_x64.exe"
    elif system == "Linux" and x64:
        try:
            distro = platform.freedesktop_os_release()
        except OSError:
            distro = {}
        family = {distro.get("ID"), *distro.get("ID_LIKE", "").split()}
        if family.intersection({"debian", "ubuntu"}):
            yield "Linux x86-64 (DEB)", prefix + "linux_x86_64.deb"
        yield "Linux x86-64 (portable)", prefix + "linux_x86_64.tar.gz"
    elif system == "Darwin":
        release = platform.mac_ver()[0].split(".")[0]
        if not release.isdecimal() or int(release) < 12:
            return
        major = int(release)
        if arch in ("arm64", "aarch64") or (x64 and _translated_mac()):
            if major < 14:
                return
            label, stem = "Mac (Apple Silicon)", "macOS_arm64"
        elif x64 and major >= 14:
            label, stem = "Intel Mac", "macOS_x86_64"
        elif x64:
            label, stem = "Intel Mac (macOS 12–13)", "macOS12_x86_64"
        else:
            return
        for ext in ("dmg", "zip"):
            yield f"{label} · {ext.upper()}", prefix + stem + "." + ext


def _details(version, payload):
    body = payload.get("body")
    notes = ""
    if isinstance(body, str):
        # DVK release notes end with a table of downloads for every platform.
        notes = re.split(r"(?im)^#{1,6} +(?:downloads?|choose your download)\s*$", body, maxsplit=1)[0]
        notes = re.sub(r"(?im)^#{1,6} +what['’]s new[^\n]*", "", notes, count=1)
        notes = re.sub(r"\[([^\]\n]+)\]\([^)]+\)", r"\1", notes)
        notes = re.sub(r"(?m)^[-*] ", "\n• ", notes.replace("**", "")).strip()
    assets = payload.get("assets")
    if isinstance(assets, list):
        names = {
            asset["name"] for asset in assets
            if isinstance(asset, dict) and isinstance(asset.get("name"), str)
            and asset.get("state") == "uploaded"
        }
        for label, name in _packages(version):
            if name in names:
                # Only use our own filenames and the stable tag validated by _result.
                return UpdateDetails(notes, label, f"{RELEASES_URL}/download/{payload['tag_name']}/{name}")
    return UpdateDetails(notes)


def _version_key(version):
    # We only compare against a final release. Any local test, beta or rc
    # precedes the final release with the same three numeric components.
    match = _VERSION.fullmatch(version) if isinstance(version, str) else None
    if not match:
        raise ValueError("Invalid version")
    return (*map(int, match.groups()[:3]), match[4] is None)


def _result(current, payload):
    if not isinstance(payload, dict) or payload.get("draft") or payload.get("prerelease"):
        raise ValueError("Expected a public release")
    tag = payload.get("tag_name")
    latest = _version_key(tag)
    if not latest[-1]:
        raise ValueError("Expected a stable version")
    version = tag.lstrip("vV")
    # Never open a URL supplied by the response. Only use the validated tag.
    url = f"{RELEASES_URL}/tag/{tag}"
    try:
        installed = _version_key(current)
    except ValueError:
        return "error", version, url, f"Latest release: {version}. Unable to identify the installed version."
    if installed < latest:
        return "available", version, url, f"Version {version} is available on GitHub."
    if installed > latest:
        return "ahead", version, url, f"This build is newer than the latest stable release ({version})."
    return "current", version, url, "You have the latest stable release."


class UpdateChecker(QObject):
    """Own one request at a time. Parent this object to the consuming dialog."""

    # Status, latest version, safe release URL, plain-text summary.
    finished = Signal(str, str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._manager = QNetworkAccessManager(self)
        self._reply = None
        self.details = UpdateDetails()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(10000)
        self._timer.timeout.connect(self._timeout)

    def check(self, current_version):
        if self._reply is not None:
            return
        self.details = UpdateDetails()
        request = QNetworkRequest(QUrl(_API_URL))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(b"User-Agent", b"DVK-GUI")
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        self._current = current_version
        self._reply = self._manager.get(request)
        self._reply.finished.connect(self._complete)
        self._timer.start()

    @Slot()
    def _timeout(self):
        reply = self._reply
        if reply is None:
            return
        self._reply = None
        reply.finished.disconnect(self._complete)
        reply.abort()
        reply.deleteLater()
        self.finished.emit("error", "", RELEASES_URL, "Update check timed out. Try again or visit GitHub.")

    @Slot()
    def _complete(self):
        self._timer.stop()
        reply = self._reply
        self._reply = None
        reply.deleteLater()
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        if status in (403, 429):
            message = "GitHub limited this request. Try again later or visit the releases page."
        elif status == 404:
            message = "No public release was found. Check the releases page on GitHub."
        elif status != 200 or reply.error() != QNetworkReply.NetworkError.NoError:
            message = "Could not reach GitHub. Check your connection or visit the releases page."
        else:
            try:
                payload = json.loads(bytes(reply.readAll()))
                result = _result(self._current, payload)
                if result[0] == "available":
                    self.details = _details(result[1], payload)
            except (ValueError, RecursionError):
                message = "Could not read the release information. Check the releases page on GitHub."
            else:
                self.finished.emit(*result)
                return
        self.finished.emit("error", "", RELEASES_URL, message)
