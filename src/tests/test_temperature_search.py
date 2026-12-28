"""Regression checks for temperature-window exploration."""

import csv
import os
from types import SimpleNamespace

import pytest

from src.reset_model import load_reset
from src.temperature_search import Window, rank_windows, scan_windows, search_windows
from .reset_inputs import write_rounds


@pytest.fixture
def specimen(tmp_path):
    return load_reset(*write_rounds(tmp_path))["S01"]["S01"]


def test_scan_matches_manual_fits_without_mutation(specimen):
    specimen.REchange_temp(100, 400)
    original = [vars(obj).copy() for obj in (specimen, specimen.specimen1, specimen.specimen2)]
    result = search_windows(specimen)
    assert len(result) == 15
    assert [w.drift for w in result] == sorted(w.drift for w in result)
    for obj, attrs in zip((specimen, specimen.specimen1, specimen.specimen2), original):
        assert vars(obj).keys() == attrs.keys()
        assert all(getattr(obj, name) is value for name, value in attrs.items())
    target = next(w for w in result if (w.lower, w.upper) == (100, 400))
    assert target.field == pytest.approx(specimen.B_reset)
    assert target.sigma == pytest.approx(specimen.B_resetsigma)
    assert target.neighbors == 4
    changes = []
    for bounds in ((0, 400), (200, 400), (100, 300), (100, 500)):
        specimen.REchange_temp(*bounds)
        changes.append(abs(specimen.B_reset - target.field))
    assert target.drift == pytest.approx(max(changes))


def test_rank_does_not_bridge_failed_windows_or_count_diagonals():
    def fit(a, b, field):
        return Window(a, b, b-a+1, b-a+1, field, None, None, None, None)

    result = rank_windows(range(6), [fit(0, 2, 11), None, fit(0, 4, 19), fit(1, 4, 20)])
    assert [(w.drift, w.neighbors) for w in result] == [(1, 1), (1, 1), (None, 0)]
    assert result[0].steps == 5


def test_scan_skips_failed_fit_and_can_stop_early(specimen, monkeypatch):
    original = type(specimen).REchange_temp

    def fail_first(self, low, high):
        if (low, high) == (0, 200):
            raise ValueError("invalid fit")
        original(self, low, high)

    monkeypatch.setattr(type(specimen), "REchange_temp", fail_first)
    scan = scan_windows(specimen)
    assert next(scan) is None
    assert next(scan).upper == 300
    scan.close()
    assert specimen.upperTemp == 580


def test_dialog_filters_clicks_and_exports(specimen, tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QFileDialog
    from src.temperature_dialog import TemperatureDialog

    app = QApplication.instance() or QApplication([])
    dialog = TemperatureDialog(specimen)
    while dialog.timer.isActive():
        dialog._advance()
    dialog.show()
    app.processEvents()
    assert not dialog.grab().isNull()
    assert dialog.table.rowCount() == 15
    def full_range():
        return next(w for w in dialog.visible_windows if (w.lower, w.upper) == (0, 580))
    assert full_range().scat == 1
    dialog.table.setCurrentCell(dialog.visible_windows.index(full_range()), 0)
    dialog.beta.setValue(.02)
    assert dialog.selected == full_range() and full_range().scat == 0 and specimen.scat
    dialog.beta.setValue(dialog.beta.minimum())
    assert full_range().scat == 1
    dialog.min_neighbors.setValue(4)
    assert dialog.visible_windows and all(w.neighbors == 4 for w in dialog.visible_windows)
    dialog.min_neighbors.setValue(0)
    dialog._click(SimpleNamespace(inaxes=dialog.ax, xdata=1, ydata=4))
    selected = dialog.selected
    assert (selected.lower, selected.upper) == (100, 400)
    dialog.metric_combo.setCurrentIndex(1)
    dialog.minimum.setValue(4)
    assert dialog.selected == selected
    assert dialog.table.rowCount() == 10
    path = tmp_path / "windows.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    dialog._export()
    with path.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 10
    assert rows[0]["Specimen"] == "S01"
    assert float(rows[0]["SCAT β"]) == .1
    assert int(rows[0]["SCAT (1/0)"]) == dialog.visible_windows[0].scat
    assert float(rows[0]["CAL"]) == dialog.visible_windows[0].cal
    assert float(rows[0]["Max ΔB (µT)"]) == dialog.visible_windows[0].drift
    path = tmp_path / "heatmap.png"
    dialog._save_map()
    assert path.read_bytes().startswith(b"\x89PNG")
    dialog.beta.setValue(0)
    assert not dialog.apply.isEnabled()
    assert dialog.selected is None
    dialog.reject()
    assert specimen.upperTemp == 580
    app.processEvents()


def test_apply_updates_fit_and_view(specimen, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QWidget
    from src.temperature_dialog import TemperatureDialog, show_temperature_search

    app = QApplication.instance() or QApplication([])
    parent = QWidget()
    updates = []
    parent.data_tab = SimpleNamespace(
        current_specimen=specimen,
        populate_range_lists_from_resetdata=lambda: updates.append("ranges"),
        update_parameters_from_resetdata=lambda: updates.append("parameters"),
        update_plots_from_resetdata=lambda: updates.append("plots"),
    )

    def choose(dialog):
        while dialog.timer.isActive():
            dialog._advance()
        dialog._click(SimpleNamespace(inaxes=dialog.ax, xdata=1, ydata=4))
        dialog.apply.click()
        return dialog.result()

    monkeypatch.setattr(TemperatureDialog, "exec", choose)
    assert show_temperature_search(parent)
    assert (specimen.lowerTemp, specimen.upperTemp) == (100, 400)
    assert specimen.B_reset == pytest.approx(44.8432662785135)
    assert updates == ["ranges", "parameters", "plots"]
    parent.close()
    app.processEvents()
