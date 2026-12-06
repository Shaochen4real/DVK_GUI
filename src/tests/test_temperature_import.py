"""Temperature imports report only committed rows and preserve specimen identifiers."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import menu_manager as menus


class Dataset(dict):
    def siteslist(self):
        return list(self)


def test_mixed_import_skips_bad_rows_and_continues(tmp_path):
    fit = Mock(side_effect=[ValueError("degenerate fit"), False, None])
    specimen = SimpleNamespace(alltemps=[100, 200, 300], REchange_temp=fit)
    loader = menus.TemperatureLoader(Dataset({"001": {"001": specimen}}))
    path = tmp_path / "ranges.csv"
    path.write_text(
        "specimen,lower temperature,upper temperature\n"
        "missing,100,200\n001,,200\n001,bad,200\n001,100,inf\n"
        "001,200,100\n001,100,100\n001,150,300\n"
        "001,100,200\n001,200,300\n001,100,300\n",
        encoding="utf-8",
    )
    rows = loader.load_from_file(str(path))
    assert loader.apply_temperatures(rows) == 1
    assert fit.call_count == 3
    fit.assert_called_with(100, 300)
    assert len(loader.failures) == 9
    assert "Row 9 (001): degenerate fit" in loader.failures
    assert loader.apply_temperatures(rows.iloc[:0]) == 0
    assert not loader.failures


@pytest.mark.parametrize("valid", [True, False])
def test_menu_reports_skipped_rows_and_does_not_refit(tmp_path, monkeypatch, valid):
    fit = Mock(return_value=None)
    specimen = SimpleNamespace(lowerTemp=100, upperTemp=200, REchange_temp=fit)
    tab = SimpleNamespace(current_specimen=specimen, update_parameters_from_resetdata=Mock())
    status = Mock()
    window = SimpleNamespace(
        resetclass=Dataset(NA={"NA": specimen}), data_tab=tab, statusBar=lambda: status
    )
    path = tmp_path / "ranges.csv"
    rows = [["unknown", 100, 200]]
    if valid:
        rows.append(["NA", 100, 200])
    pd.DataFrame(rows, columns=menus.TemperatureLoader.REQUIRED_COLUMNS).to_csv(path, index=False)
    monkeypatch.setattr(menus.QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    warning = Mock()
    monkeypatch.setattr(menus.QMessageBox, "warning", warning)
    menus.MenuManager(window).load_temperature_file()
    assert fit.call_count == tab.update_parameters_from_resetdata.call_count == int(valid)
    assert f"{int(valid)} row(s) applied, 1 skipped" in status.showMessage.call_args.args[0]
    assert "Row 2 (unknown)" in warning.call_args.args[2]


def test_export_blanks_invalid_values_but_keeps_zero_and_false():
    specimen = SimpleNamespace(
        B_reset=float("inf"), B_resetsigma=float("nan"), kbanc=1, addk=float("inf"),
        R1dang=1+2j, q=0, scat=False,
    )
    row = menus.ExportManager(Dataset(S={"S": specimen})).collect_export_data().iloc[0]
    for column in ["B_reset (μT)", "error (μT)", "HTslop", "Slop/HTslop", "Round 1 DANG"]:
        assert row[column] == ""
    assert row["q"] == 0
    assert row["SCAT"] == False
