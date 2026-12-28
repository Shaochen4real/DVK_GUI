"""Exercise portable project files through the real window and RESET importer."""

import json
import os
from pathlib import Path
import sys
from unittest.mock import Mock
from zipfile import ZipFile

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication, QMessageBox
from main_window import MainWindow
import project_io as projects
from .reset_inputs import write_rounds


@pytest.fixture
def window(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(MainWindow, "restore_settings", lambda self: None)
    monkeypatch.setattr(MainWindow, "save_settings", lambda self: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, msg: pytest.fail(f"{title}: {msg}"))
    ui = MainWindow()
    paths = write_rounds(tmp_path)
    for path in paths:
        frame = pd.read_csv(path)
        pd.concat([frame, frame.assign(specimen="S02")]).to_csv(path, index=False)
    # Exercise non-ASCII paths for imported data and saved projects.
    lab = tmp_path / "lab_field_50_µT.csv"
    lab.write_text("specimen,lab_f\nS01,50\nS02,60\n", encoding="utf8")
    paths.append(str(lab))
    ui.menu_manager._on_data_processed(projects.load_reset(*paths), *paths)
    yield ui
    ui.deleteLater()
    app.processEvents()


def file_picker(monkeypatch, path):
    picker = Mock()
    picker.return_value.exec.return_value = True
    picker.return_value.selectedFiles.return_value = [str(path)]
    picker.getOpenFileName.return_value = (str(path), "")
    monkeypatch.setattr(projects, "QFileDialog", picker)
    return picker


def test_import_and_reimport_display_first_specimen(window):
    tab = window.data_tab

    def check_first():
        assert tab.specimen_combo.currentText() == "S01"
        assert tab.current_specimen is window.resetclass["S01"]["S01"]
        assert tab.get_current_range_values() == (580, 0)
        assert len(tab.canvases) == 6
        assert all(canvas.ax.has_data() for canvas in tab.canvases)

    check_first()
    tab.specimen_combo.setCurrentText("S02")
    paths = window.r1_file_path, window.r2_file_path, window.labf_file_path
    window.menu_manager._on_data_processed(projects.load_reset(*paths), *paths)
    check_first()


def test_restore_batch_scat_before_opening_filter(window, tmp_path):
    state = dict(projects._analysis(window), selected="S01", zoom=.4)
    state["filters"] = {"rules": [["beta", "<=", .02]]}
    path = tmp_path / "scat.dvk"
    projects.write_project(path, window._project_sources, state)
    data, _, _ = projects.read_project(path)
    for name in data.siteslist():
        sample = data[name][name]
        assert sample.scat_beta == .02 and sample.scat is False


def test_save_restore_and_save_as(window, tmp_path, monkeypatch):
    path = tmp_path / "portable_400°C.dvk"
    picker = file_picker(monkeypatch, path)
    tab = window.data_tab
    window.resetclass["S01"]["S01"].REchange_temp(100, 300)
    tab.specimen_combo.setCurrentText("S02")
    tab.range_down_combo.setCurrentText("100°C")
    tab.range_up_combo.setCurrentText("400°C")
    tab.plot_styles["R1zplot"]["markersize"] = 9
    tab._set_width_ratio(.6)
    window.batch_filters = {"name": "S", "rules": [["n", ">=", 4.0]], "view": "All"}
    for source in (window.r1_file_path, window.r2_file_path, window.labf_file_path):
        Path(source).unlink()
    assert projects.save_project(window)
    assert (tab.current_specimen.lowerTemp, tab.current_specimen.upperTemp) == (100, 400)
    field = tab.current_specimen.B_reset
    assert projects.confirm_replace(window)
    window.batch_filters = {}
    tab._set_width_ratio(.4)
    tab.plot_styles["R1zplot"]["markersize"] = 4
    tab.specimen_combo.setCurrentIndex(0)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Cancel)
    assert not projects.open_project(window)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Discard)
    assert projects.open_project(window)
    assert window.project_path == path
    assert tab.specimen_combo.currentText() == "S02"
    assert tab.current_specimen is window.resetclass["S02"]["S02"]
    assert tab.get_current_range_values() == (400, 100)
    assert tab.current_specimen.B_reset == pytest.approx(field)
    assert window.resetclass["S01"]["S01"].upperTemp == 300
    assert window.batch_filters["rules"] == [["n", ">=", 4.0]]
    assert tab.plot_styles["R1zplot"]["markersize"] == 9
    assert tab._get_current_width_ratio() == .6
    assert Path(window.labf_file_path).is_file()
    assert all(window.menu_manager.get_data_view_button_states().values())
    copy = tmp_path / "copy.dvk"
    picker.return_value.selectedFiles.return_value = [str(copy)]
    assert projects.save_project(window, save_as=True)
    assert window.project_path == copy and path.exists()
    assert projects.save_project(window)
    assert picker.call_count == 2


def test_legacy_project_saves_as_dvk_without_overwriting(window, tmp_path, monkeypatch):
    legacy = tmp_path / "old.ipreset"
    target = legacy.with_suffix(".dvk")
    sources = window._project_sources
    manifest = dict(projects._analysis(window), selected=None, zoom=.4,
                    format="ipRESET", version=1, inputs=sources.names)
    with ZipFile(legacy, "w") as archive:
        archive.writestr("project.json", json.dumps(manifest))
        for source in sources.files.values():
            archive.write(source, "inputs/" + source.name)
    original = legacy.read_bytes()
    picker = file_picker(monkeypatch, legacy)
    assert projects.open_project(window)
    assert "*.ipreset" in picker.getOpenFileName.call_args.args[-1]
    picker.return_value.selectedFiles.return_value = [str(target)]
    assert projects.save_project(window)
    assert picker.call_args.args[2] == str(target)
    picker.return_value.setDefaultSuffix.assert_called_once_with("dvk")
    assert window.project_path == target
    assert legacy.read_bytes() == original
    with ZipFile(target) as archive:
        assert json.loads(archive.read("project.json"))["format"] == "DVK"


def test_switch_commits_pending_edit_to_original_specimen(window):
    tab = window.data_tab
    tab.specimen_combo.setCurrentText("S01")
    tab.range_down_combo.setCurrentText("100°C")
    tab.range_up_combo.setCurrentText("400°C")
    tab.specimen_combo.setCurrentText("S02")
    first = window.resetclass["S01"]["S01"]
    assert (first.lowerTemp, first.upperTemp) == (100, 400)
    assert tab.current_specimen.upperTemp == 580
    assert not tab._range_debounce_timer.is_pending()


def test_invalid_project_preserves_open_model(window, tmp_path, monkeypatch):
    path = tmp_path / "bad.dvk"
    file_picker(monkeypatch, path)
    data = window.resetclass
    state = dict(projects._analysis(window), selected=None, zoom=.4)
    state["ranges"]["S02"] = [101, 400, 101, 400]
    projects.write_project(path, window._project_sources, state)
    warning = Mock()
    monkeypatch.setattr(QMessageBox, "warning", warning)
    assert not projects.open_project(window)
    assert "S02" in warning.call_args.args[-1]
    assert window.resetclass is data and window.project_path is None


def test_opening_filters_on_restored_project_is_not_an_edit(window, tmp_path, monkeypatch):
    from batch_filter import BatchFilterDialog

    # Explicitly save an unselected project even though imports now select S01.
    window.data_tab.specimen_combo.setCurrentIndex(0)
    file_picker(monkeypatch, tmp_path / "empty-filters.dvk")
    assert projects.save_project(window)
    assert projects.open_project(window)
    assert window.data_tab.current_specimen is None
    dialog = BatchFilterDialog(window)
    dialog.close()
    monkeypatch.setattr(QMessageBox, "question", lambda *a: pytest.fail("Unexpected save prompt"))
    assert projects.confirm_replace(window)


def test_failed_save_keeps_previous_file(window, tmp_path, monkeypatch):
    path = tmp_path / "safe.dvk"
    file_picker(monkeypatch, path)
    assert projects.save_project(window)
    before = path.read_bytes()
    window._project_sources.files["r2"].unlink()
    monkeypatch.setattr(QMessageBox, "warning", Mock())
    assert not projects.save_project(window)
    assert path.read_bytes() == before


def test_paired_style_menus_redraw_and_round_trip(window, tmp_path, monkeypatch):
    from color_picker import PlotStyleConfigDialog

    tab = window.data_tab
    tab.specimen_combo.setCurrentText("S01")
    manager = window.menu_manager
    manager.update_plot_menu_items()
    actions = manager.style_menu.actions()
    assert [a.text() for a in actions] == [
        "Rresetplot", "R1R2MTchange", "Zijderveld plots", "Equal area plots"]
    opened = []

    def edit(dialog):
        opened.append(dialog.windowTitle())
        dialog.input_widgets["markersize"].setValue(11)
        dialog.apply_style()
        dialog.reset_to_default()
        assert dialog.input_widgets["markersize"].value() == dialog.default_style["markersize"]
        dialog.apply_style()
        dialog.input_widgets["markersize"].setValue(12)
        dialog.apply_style()

    monkeypatch.setattr(PlotStyleConfigDialog, "exec", edit)
    for action, pair in zip(actions[2:], ((2, 3), (4, 5))):
        before = [canvas.fig for canvas in tab.canvases]
        action.trigger()
        assert opened[-1].endswith(action.text())
        for index, canvas in enumerate(tab.canvases):
            assert (canvas.fig is not before[index]) == (index in pair)
        for index in pair:
            assert tab.plot_styles[tab.plot_titles[index]]["markersize"] == 12

    file_picker(monkeypatch, tmp_path / "paired.dvk")
    assert projects.save_project(window)
    assert projects.open_project(window)
    assert all(tab.plot_styles[title]["markersize"] == 12 for title in tab.plot_titles[2:])
