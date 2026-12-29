"""Exercise update checks without contacting GitHub."""

import json
import os
from pathlib import Path
import sys
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import update_check
from update_check import RELEASES_URL, UpdateChecker, UpdateDetails, _result


@pytest.mark.parametrize("current,tag,status", [
    ("1.1.0", "v1.1.0", "current"),
    ("v1.9.1", "1.10.0", "available"),
    ("1.1.0-test.5", "v1.1.0", "available"),
    ("1.1.0-beta.2", "v1.1.0", "available"),
    ("1.1.0-rc.1", "v1.1.0", "available"),
    ("1.2.0-test.1", "v1.1.0", "ahead"),
    ("unknown", "v1.1.0", "error"),
])
def test_release_comparison(current, tag, status):
    result = _result(current, {"tag_name": tag, "html_url": "https://example.org/"})
    assert result[:3] == (status, tag.lstrip("v"), f"{RELEASES_URL}/tag/{tag}")
    assert result[3]


class Reply(QObject):
    finished = Signal()
    status = 200
    body = b'{"tag_name":"v1.2.0"}'
    aborted = False

    def attribute(self, key):
        return self.status

    def error(self):
        return QNetworkReply.NetworkError.NoError

    def readAll(self):
        return self.body

    def abort(self):
        self.aborted = True
        self.finished.emit()


@pytest.fixture
def pending():
    app = QApplication.instance() or QApplication([])
    checker = UpdateChecker()
    reply = Reply(checker)
    checker._manager = Mock()
    checker._manager.get.return_value = reply
    results = []
    checker.finished.connect(lambda *args: results.append(args))
    checker.check("1.1.0")
    yield checker, reply, results
    checker.deleteLater()
    app.processEvents()


def test_single_pending_request_and_success(pending):
    checker, reply, results = pending
    checker.check("1.2.0")
    checker._manager.get.assert_called_once()
    request = checker._manager.get.call_args.args[0]
    assert request.url().toString() == "https://api.github.com/repos/Shaochen4real/DVK_GUI/releases/latest"
    assert not results
    reply.finished.emit()
    assert results[0][:3] == ("available", "1.2.0", RELEASES_URL + "/tag/v1.2.0")
    assert not checker._timer.isActive()


@pytest.mark.parametrize("system,arch,release,expected", [
    ("Windows", "AMD64", "", "DVK_GUI_Setup_1.2.0_x64.exe"),
    ("Windows", "x86", "", None),
    ("Darwin", "arm64", "14.0", "DVK_GUI_1.2.0_macOS_arm64.dmg"),
    ("Darwin", "x86_64", "15.1", "DVK_GUI_1.2.0_macOS_x86_64.dmg"),
    ("Darwin", "x86_64", "12.7", "DVK_GUI_1.2.0_macOS12_x86_64.zip"),
    ("Darwin", "x86_64", "13.6", "DVK_GUI_1.2.0_macOS12_x86_64.zip"),
    ("Darwin", "x86_64", "11.6", None),
    ("Darwin", "arm64", "13.5", None),
    ("Darwin", "x86_64", "", None),
    ("Darwin", "Rosetta", "26.0", "DVK_GUI_1.2.0_macOS_arm64.dmg"),
    ("Linux", "x86_64", "debian", "DVK_GUI_1.2.0_linux_x86_64.deb"),
    ("Linux", "x86_64", "ubuntu", "DVK_GUI_1.2.0_linux_x86_64.deb"),
    ("Linux", "x86_64", "fedora", "DVK_GUI_1.2.0_linux_x86_64.tar.gz"),
    ("Linux", "aarch64", "debian", None),
    ("FreeBSD", "x86_64", "", None),
])
def test_matching_release_download(pending, monkeypatch, system, arch, release, expected):
    checker, reply, results = pending
    monkeypatch.setattr(update_check.platform, "system", lambda: system)
    monkeypatch.setattr(update_check.platform, "machine", lambda: "x86_64" if arch == "Rosetta" else arch)
    monkeypatch.setattr(update_check.platform, "mac_ver", lambda: (release, "", arch))
    monkeypatch.setattr(update_check, "_translated_mac", lambda: arch == "Rosetta")
    monkeypatch.setattr(update_check.platform, "freedesktop_os_release",
                        lambda: {"ID": release, "ID_LIKE": "debian" if release == "ubuntu" else ""})
    names = ["DVK_GUI_Setup_1.2.0_x64.exe", "DVK_GUI_1.2.0_Android.apk",
             "DVK_GUI_1.2.0_macOS_x86_64.zip", "DVK_GUI_1.2.0_macOS_x86_64.dmg",
             "DVK_GUI_1.2.0_macOS12_x86_64.zip", "DVK_GUI_1.2.0_macOS_arm64.dmg",
             "DVK_GUI_1.2.0_linux_x86_64.tar.gz", "DVK_GUI_1.2.0_linux_x86_64.deb"]
    reply.body = json.dumps({
        "tag_name": "v1.2.0",
        "body": "## What's new in 1.2.0\r\n- **New plots**\r\n## Downloads\r\n| Files |",
        "assets": [{"name": name, "state": "uploaded", "browser_download_url": "https://example.org/"}
                   for name in names],
    }).encode()
    reply.finished.emit()
    assert results[0][0] == "available"
    assert checker.details.notes == "• New plots"
    assert checker.details.download_url == (f"{RELEASES_URL}/download/v1.2.0/{expected}" if expected else "")
    assert bool(checker.details.package) == bool(expected)
    retry = Reply(checker)
    retry.body = reply.body
    checker._manager.get.return_value = retry
    checker.check("1.2.0")
    assert checker.details == UpdateDetails()
    retry.finished.emit()
    assert results[-1][0] == "current"
    assert checker.details == UpdateDetails()


def test_missing_upload_keeps_notes_and_release_only(pending, monkeypatch):
    checker, reply, results = pending
    monkeypatch.setattr(update_check.platform, "system", lambda: "Windows")
    monkeypatch.setattr(update_check.platform, "machine", lambda: "AMD64")
    reply.body = json.dumps({
        "tag_name": "1.2.0", "body": "Fixes\n## Choose your download\nOld table",
        "assets": [None, {"name": "DVK_GUI_Setup_1.2.0_x64.exe", "state": "starter"},
                   {"name": "DVK_GUI_Setup_1.1.0_x64.exe", "state": "uploaded"},
                   {"name": "DVK_GUI_Setup_1.2.0_x64.exe.bat", "state": "uploaded"}],
    }).encode()
    reply.finished.emit()
    assert results[0][:3] == ("available", "1.2.0", RELEASES_URL + "/tag/1.2.0")
    assert checker.details == UpdateDetails("Fixes")


@pytest.mark.parametrize("status,body", [
    (None, b""), (302, b""), (403, b""), (404, b""), (429, b""), (500, b""),
    (200, b"not JSON"), (200, b"[]"), (200, b"{}"),
    (200, b'{"tag_name":"v2.0.0/../../bad"}'),
    (200, b'{"tag_name":"v2.0.0","draft":true}'),
    (200, b'{"tag_name":"v2.0.0","prerelease":true}'),
    (200, b'{"tag_name":"v2.0.0-beta.1"}'),
])
def test_failure_keeps_manual_release_link(pending, status, body):
    checker, reply, results = pending
    reply.status, reply.body = status, body
    reply.finished.emit()
    assert results[0][:3] == ("error", "", RELEASES_URL)
    assert results[0][3]


def test_timeout_emits_once_and_allows_retry(pending):
    checker, reply, results = pending
    checker._timer.timeout.emit()
    assert reply.aborted
    assert len(results) == 1 and results[0][0] == "error"
    retry = Reply(checker)
    checker._manager.get.return_value = retry
    checker.check("1.2.0")
    retry.finished.emit()
    assert [result[0] for result in results] == ["error", "current"]
