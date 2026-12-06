"""Exercise both Help actions without launching a browser or making a request."""

import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QTabWidget

import about_dialog
from app_version import APP_VERSION
from menu_manager import MenuManager
from update_check import RELEASES_URL


def test_help_menu_navigation_and_update_retry(monkeypatch):
    app = QApplication.instance() or QApplication([])
    opened, checks = [], []
    monkeypatch.setattr(about_dialog.QDesktopServices, "openUrl",
                        lambda url: opened.append(url.toString()) or True)
    monkeypatch.setattr(about_dialog.UpdateChecker, "check",
                        lambda self, version: checks.append(version))
    window = QMainWindow()
    manager = MenuManager(window)
    manager.create_menu_bar()
    actions = window.menuBar().actions()
    assert "About This App" not in [a.text() for a in actions]
    menu = next(a.menu() for a in actions if a.text() == "Help")
    assert [a.text() for a in menu.actions()] == ["Help", "About This App"]
    guide, about = menu.actions()
    guide.trigger()
    assert opened == ["https://github.com/Shaochen4real/DVK_GUI#readme"]
    assert not checks

    about.trigger()
    app.processEvents()
    dialog = window.findChild(about_dialog.AboutDialog)
    assert dialog.isVisible() and checks == [APP_VERSION]
    assert dialog.findChild(QTabWidget).tabText(1) == "Quick Start"
    assert not dialog.retry.isEnabled()
    release = RELEASES_URL + "/tag/v2.0.0"
    dialog.checker.finished.emit("available", "2.0.0", release, "Update available")
    assert dialog.retry.isEnabled() and "2.0.0" in dialog.releases.text()
    assert len(opened) == 1
    dialog.releases.click()
    assert opened[-1] == release
    dialog.retry.click()
    assert checks == [APP_VERSION, APP_VERSION]
    dialog.checker.finished.emit("error", "", RELEASES_URL, "Offline")
    assert dialog.status.text() == "Offline"
    dialog.releases.click()
    assert opened[-1] == RELEASES_URL
    dialog.close()
    QCoreApplication.sendPostedEvents(dialog, QEvent.Type.DeferredDelete)
    assert window.findChild(about_dialog.AboutDialog) is None
    window.close()


def test_about_logo_and_references(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(about_dialog.UpdateChecker, "check", lambda *_: None)
    opened = []
    monkeypatch.setattr(about_dialog.QDesktopServices, "openUrl",
                        lambda url: opened.append(url.toString()) or True)
    dialog = about_dialog.AboutDialog(None)
    logo = next(label for label in dialog.findChildren(QLabel)
                if label.accessibleName() == "PPML logo")
    assert logo.pixmap().toImage().pixelColor(0, 0).alpha() == 0
    assert "background: transparent" in logo.styleSheet()
    references = dialog.findChild(QLabel, "references")
    doi = "https://doi.org/10.1029/2020GL091617"
    assert f'<a href="{doi}">Wang et. al., 2021</a>' in references.text()
    assert "Wang et. al., in preparation (DOI pending)" in references.text()
    assert references.text().count("href=") == 1
    references.linkActivated.emit(doi)
    assert opened == [doi]
    dialog.close()
    app.processEvents()
