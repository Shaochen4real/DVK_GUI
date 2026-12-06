"""Exercise update checks without contacting GitHub."""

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

from update_check import RELEASES_URL, UpdateChecker, _result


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
