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
