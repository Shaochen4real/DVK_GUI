"""Regression coverage for screening, including sorting and portable criteria."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox, QFileDialog, QWidget
from batch_filter import BatchFilterDialog, failures, validate_filters
from menu_manager import ExportManager
from reset_model import load_reset
from spdipr import scat_beta_from_rules
from temperature_search import search_windows
from .reset_inputs import write_rounds


class Dataset(dict):
    def siteslist(self):
        return list(self)


@pytest.mark.parametrize("bad", [
    {"rules": [["n", ">", float("nan")]]}, {"rules": [["q", "==", 1]]},
    {"view": "unknown"}, {"rules": [["unknown", "=", 0]]}, {"name": 1},
])
def test_invalid_saved_filters(bad):
    with pytest.raises(ValueError):
        validate_filters(bad)


def test_raw_thresholds_and_missing_values():
    assert failures({"β": .10001}, [["beta", "<=", .1]])
    assert "unavailable" in failures({"q": ""}, [["q", "!=", 0]])
    assert not failures({"SCAT": False, "q": 0}, [["scat", "=", 0], ["q", ">=", 0]])


def test_computed_statistics_are_screened_before_rounding(tmp_path):
    model = load_reset(*write_rounds(tmp_path))
    model["S01"]["S01"].REchange_temp(100, 400)
    row = ExportManager(model).collect_export_data().iloc[0]
    # Each rule would pass if the statistic were rounded to its old precision.
    for rule in (["f", "<=", .503], ["fvds", "<=", .517], ["g", ">=", .655], ["q", ">=", 16.4]):
        assert "requires" in failures(row, [rule])


def test_positive_slope_retains_signed_field_and_only_active_rules_apply(tmp_path):
    first, second = write_rounds(tmp_path)
    data = pd.read_csv(first)
    data["moment"] = data["moment"].to_numpy()[::-1]
    data.to_csv(first, index=False)
    model = load_reset(first, second)
    sample = model["S01"]["S01"]
    sample.REchange_temp(100, 400)
    row = ExportManager(model).collect_export_data().iloc[0]
    assert row["Slop"] > 0
    assert row["B_reset (μT)"] == pytest.approx(-50 * row["Slop"])
    assert row["error (μT)"] > 0
    assert sample.B_resetdown < sample.B_reset < sample.B_resetup
    assert sample.kline[1, 1] > sample.kline[0, 1]
    assert not failures(row, [])
    assert not failures(row, [["n", ">=", 4], ["B_reset", "<", 0]])
    assert failures(row, [["B_reset", ">", 0]])
    window = next(w for w in search_windows(sample) if (w.lower, w.upper) == (100, 400))
    assert window.field == sample.B_reset and window.neighbors == 4
    sample.REchange_temp(100, 200)
    assert sample.B_reset < 0 and sample.B_resetsigma is None


def test_scat_uses_tightest_beta_upper_bound():
    assert scat_beta_from_rules([["beta", ">=", .04], ["beta", "!=", .03]]) == .1
    assert scat_beta_from_rules([["beta", "<", .2]]) == .2
    assert scat_beta_from_rules([["beta", "<", .02], ["beta", "<=", .07]]) == .02
    assert scat_beta_from_rules([["beta", "=", 0]]) == 0


def test_scat_tracks_rules_refits_and_exports(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = QWidget()
    window.resetclass = load_reset(*write_rounds(tmp_path))
    window.batch_filters = {}
    sample = window.resetclass["S01"]["S01"]
    field = sample.B_reset
    dialog = BatchFilterDialog(window)
    assert sample.scat and sample.beta < .02
    dialog.add_rule(rule=["beta", "<=", .02])
    assert sample.scat is False and sample.B_reset == field
    assert dialog.results[0][0] == "Passed"
    assert not dialog.visible_data().iloc[0]["SCAT"]
    assert not ExportManager(window.resetclass).collect_export_data().iloc[0]["SCAT"]
    dialog.add_rule(rule=["scat", "=", 1])
    assert dialog.results[0][0] == "Failed"
    dialog.rules.cellWidget(0, 2).setText("0.03")
    assert sample.scat and dialog.results[0][0] == "Passed"
    dialog.rules.cellWidget(0, 2).setText("0.02")
    dialog.close()
    sample.REchange_temp(100, 400)
    assert sample.scat
    sample.REchange_temp(0, 580)
    assert sample.scat is False
    reopened = BatchFilterDialog(window)
    reopened.clear_filters()
    assert sample.scat and sample.scat_beta == .1
    reopened.close()
    window.close()


def test_screen_sort_export_and_reopen(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = QWidget()
    window.resetclass = Dataset()
    window.data_tab = SimpleNamespace(specimen_combo=QComboBox())
    for name, n, sigma in [("A01", 3, .5), ("B01", 7, None), ("A02", 5, .25)]:
        sample = SimpleNamespace(specimen_name=name, n=n, B_resetsigma=sigma, lowerTemp=100, upperTemp=400)
        window.resetclass[name] = {name: sample}
        window.data_tab.specimen_combo.addItem(name)
    window.batch_filters = {"rules": [["n", ">=", 4], ["B_resetsigma_2x", "<=", .5]], "view": "Passed"}
    dialog = BatchFilterDialog(window)
    dialog.table.sortItems(0, Qt.SortOrder.DescendingOrder)
    assert list(dialog.visible_data()["specimen"]) == ["A02"]
    path = tmp_path / "filtered.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(path), "CSV (*.csv)"))
    dialog.export_visible()
    assert list(pd.read_csv(path)["specimen"]) == ["A02"]
    dialog.view.setCurrentText("Failed")
    assert list(dialog.visible_data()["specimen"]) == ["B01", "A01"]
    dialog.table.sortItems(1)
    assert sorted(dialog.visible_data()["specimen"]) == ["A01", "B01"]
    dialog.table.sortItems(0, Qt.SortOrder.DescendingOrder)
    assert "unavailable" in dialog.visible_data().iloc[0]["Reason"]
    dialog.name.setText("a0")
    assert list(dialog.visible_data()["specimen"]) == ["A01"]
    dialog.rules.cellWidget(0, 2).setText("bad")
    assert not dialog.export_button.isEnabled()
    reopened = BatchFilterDialog(window)
    assert list(reopened.visible_data()["specimen"]) == ["A01"]
    reopened.clear_filters()
    assert window.batch_filters == {}
    assert len(reopened.visible_data()) == 3
    reopened.table.setCurrentCell(1, 0)
    reopened.open_selected()
    assert window.data_tab.specimen_combo.currentText() == "A02"
    window.close()
