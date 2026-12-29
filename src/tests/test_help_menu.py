"""Exercise both Help actions without launching a browser or making a request."""

import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QCoreApplication, QEvent, QSettings
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QTabWidget

import about_dialog
from app_version import APP_VERSION
from menu_manager import MenuManager
from update_check import RELEASES_URL, UpdateDetails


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
    download = RELEASES_URL + "/download/v2.0.0/DVK_GUI_Setup_2.0.0_x64.exe"
    notes = "New plots\n<img src='https://example.org/'>"
    dialog.checker.details = UpdateDetails(notes, "Windows x64", download)
    dialog.checker.finished.emit("available", "2.0.0", release, "Update available")
    assert dialog.retry.isEnabled() and "2.0.0" in dialog.releases.text()
    assert len(opened) == 1
    assert dialog.tabs.currentIndex() == dialog.update_tab
    assert dialog.updates.notes.toPlainText() == notes
    assert dialog.updates.download.isVisible() and "Windows x64" in dialog.updates.download.text()
    dialog.updates.download.click()
    assert opened[-1] == download
    dialog.tabs.setCurrentIndex(0)
    dialog.releases.click()
    assert opened[-1] == release
    dialog.retry.click()
    assert not dialog.tabs.isTabVisible(dialog.update_tab)
    assert not dialog.updates.notes.toPlainText()
    assert checks == [APP_VERSION, APP_VERSION]
    dialog.checker.finished.emit("error", "", RELEASES_URL, "Offline")
    assert dialog.status.text() == "Offline"
    dialog.releases.click()
    assert opened[-1] == RELEASES_URL
    dialog.close()
    QCoreApplication.sendPostedEvents(dialog, QEvent.Type.DeferredDelete)
    assert window.findChild(about_dialog.AboutDialog) is None
    window.close()


def test_update_does_not_interrupt_quick_start(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(about_dialog.UpdateChecker, "check", lambda *_: None)
    dialog = about_dialog.AboutDialog(None)
    dialog.show()
    dialog.tabs.setCurrentIndex(1)
    dialog.checker.finished.emit("available", "2.0.0", RELEASES_URL + "/tag/v2.0.0", "Available")
    assert dialog.tabs.currentIndex() == 1
    dialog.tabs.setCurrentIndex(dialog.update_tab)
    assert dialog.updates.no_package.isVisible() and not dialog.updates.download.isVisible()
    assert dialog.updates.notes.toPlainText() == "No release notes were provided."
    dialog.close()
    app.processEvents()


def test_startup_only_prompts_for_available_updates(monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    checks, opened = [], []
    monkeypatch.setattr(about_dialog.UpdateChecker, "check",
                        lambda self, version: checks.append(version))
    monkeypatch.setattr(about_dialog.QDesktopServices, "openUrl",
                        lambda url: opened.append(url.toString()) or True)
    window = QMainWindow()
    path = str(tmp_path / "settings.ini")
    window.show()
    download = RELEASES_URL + "/download/v2.0.0/DVK_GUI_Setup_2.0.0_x64.exe"

    def launch(status="available", version="2.0.0"):
        window.settings = QSettings(path, QSettings.Format.IniFormat)
        about_dialog.check_on_startup(window)
        checker = window.startup_checker
        assert checks.pop() == APP_VERSION
        checker.details = UpdateDetails("Changes", "Windows x64", download)
        checker.finished.emit(status, version, RELEASES_URL + "/tag/v" + version, "Result")
        app.processEvents()
        assert window.startup_checker is None
        return window.findChild(about_dialog.StartupUpdateDialog)

    def dismiss(dialog, remember=False, close=False):
        assert dialog.isVisible() and not dialog.remember.isChecked()
        dialog.remember.setChecked(remember)
        if close:
            dialog.close()
        else:
            dialog.ignore.click()
        window.settings.sync()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    for status in ("current", "ahead", "error"):
        assert launch(status) is None
    dialog = launch()
    assert dialog.updates.notes.toPlainText() == "Changes"
    assert not opened
    dialog.updates.download.click()
    assert opened == [download]
    dismiss(dialog)
    dismiss(launch(), remember=True, close=True)
    dismiss(launch(), remember=True)
    assert launch() is None
    dismiss(launch(version="2.1.0"))
    assert window.settings.value(about_dialog.IGNORED_VERSION) == "2.0.0"
    window.close()


def test_manual_check_reuses_startup_request_and_shows_ignored_version(monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(about_dialog.UpdateChecker, "check", lambda *_: None)
    window = QMainWindow()
    window.settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    window.settings.setValue(about_dialog.IGNORED_VERSION, "2.0.0")
    window.show()
    about_dialog.check_on_startup(window)
    checker = window.startup_checker
    dialog = about_dialog.AboutDialog(window)
    dialog.open()
    assert dialog.checker is checker
    checker.finished.emit("available", "2.0.0", RELEASES_URL + "/tag/v2.0.0", "New version")
    app.processEvents()
    assert dialog.tabs.currentIndex() == dialog.update_tab
    assert not window.findChild(about_dialog.StartupUpdateDialog)
    dialog.close()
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
