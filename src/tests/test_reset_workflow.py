"""Exercise the production RESET model and exporters with synthetic thermal steps."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from menu_manager import ExportManager, ExportTemperatureManager, TemperatureLoader
from .reset_inputs import write_rounds


def test_dialog_fits_in_worker_and_can_retry(tmp_path, monkeypatch):
    from PySide6.QtCore import QEventLoop, QThread, QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox
    from data_tab import DataReadDialog
    import mqPintGUI as mq

    app = QApplication.instance() or QApplication([])
    dialog = DataReadDialog()
    dialog.r1_file, dialog.r2_file = write_rounds(tmp_path)
    loop = QEventLoop()
    errors, results, threads = [], [], []
    original = mq.Resetspecimen._calculate_B_reset

    def fit(sample):
        threads.append(QThread.currentThread() == app.thread())
        if len(threads) == 1:
            raise ValueError("simulated fit failure")
        return original(sample)

    def failed(parent, title, message):
        errors.append(message)
        loop.quit()

    def received(dataset, *paths):
        results.append((dataset, QThread.currentThread() == app.thread()))
        loop.quit()

    monkeypatch.setattr(mq.Resetspecimen, "_calculate_B_reset", fit)
    monkeypatch.setattr(QMessageBox, "critical", failed)
    dialog.data_processed.connect(received)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    for attempt in range(2):
        timer.start(15000)
        dialog.process_data()
        loop.exec()
        assert timer.isActive(), "Timed out waiting for the import dialog"
        timer.stop()
        assert dialog.worker_thread is None
        if attempt == 0:
            assert "simulated fit failure" in errors[0]
            assert dialog.process_btn.isEnabled() and not results

    assert threads == [False, False]
    dataset, delivered_on_main_thread = results[0]
    assert delivered_on_main_thread
    sample = dataset["S01"]["S01"]
    assert sample._Rresetplot_figure is None
    sample.REchange_temp(100, 400)
    assert sample.B_reset == pytest.approx(44.8432662785135)
    dialog.close()


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    import data_read_convert as convert
    import mqPintGUI as mq

    folder = tmp_path_factory.mktemp("reset")
    a, info_a, _, b, info_b, _ = convert.irresettype_convert(*write_rounds(folder))
    return mq.makereset(mq.makemqPint(a, info_a), mq.makemqPint(b, info_b))


@pytest.mark.parametrize("extension", ["csv", "txt", "xlsx"])
def test_temperature_round_trip(dataset, tmp_path, extension):
    specimen = dataset["S01"]["S01"]
    specimen.REchange_temp(100, 400)
    expected = specimen.B_reset
    assert pd.notna(expected)
    writer = ExportTemperatureManager(dataset)
    path = str(tmp_path / f"ranges.{extension}")
    getattr(writer, f"export_to_{extension}")(path, writer.collect_temperature_data())
    specimen.REchange_temp(100, 580)
    reader = TemperatureLoader(dataset)
    assert reader.apply_temperatures(reader.load_from_file(path)) == 1
    assert (specimen.lowerTemp, specimen.upperTemp) == (100, 400)
    assert specimen.B_reset == pytest.approx(expected)


@pytest.mark.parametrize(("upper", "column"), [(300, "k'"), (200, "q")])
def test_export_clears_unavailable_statistics(dataset, upper, column):
    specimen = dataset["S01"]["S01"]
    export = ExportManager(dataset)
    specimen.REchange_temp(100, 400)
    if pd.isna(export.collect_export_data().iloc[0][column]):
        pytest.fail("The initial range must have a valid statistic")
    specimen.REchange_temp(100, upper)
    value = export.collect_export_data().iloc[0][column]
    assert pd.isna(value) or value == ""


def test_failed_temperature_import_preserves_range():
    def fail(*args):
        raise ValueError("Simulated fit failure")

    specimen = SimpleNamespace(lowerTemp=100, upperTemp=400, REchange_temp=fail)

    class Dataset(dict):
        def siteslist(self):
            return list(self)

    loader = TemperatureLoader(Dataset(S01={"S01": specimen}))
    rows = pd.DataFrame([["S01", 200, 500]], columns=loader.REQUIRED_COLUMNS)
    count = loader.apply_temperatures(rows)
    assert (count, specimen.lowerTemp, specimen.upperTemp) == (0, 100, 400)


def test_narrow_then_restore_range(dataset):
    from data_tab import DataTab

    specimen = dataset["S01"]["S01"]
    specimen.REchange_temp(100, 400)
    original = ExportManager(dataset).collect_export_data()
    for _ in range(2):  # Also exercise the repeated-range cache path.
        specimen.REchange_temp(100, 200)
        for obj in (specimen, specimen.specimen1, specimen.specimen2):
            for name in ("f", "g", "q", "g_lim", "scat", "beta", "fvds", "k_prime"):
                assert getattr(obj, name) is None, name
        for name in ("R1mad_free", "R1dang", "R2mad_free", "R2dang",
                     "B_resetsigma", "B_resetup", "B_resetdown"):
            assert getattr(specimen, name) is None, name
        row = ExportManager(dataset).collect_export_data().iloc[0]
        assert row["B_reset (μT)"] == pytest.approx(specimen.B_reset)
        assert row["error (μT)"] == ""
        tab = SimpleNamespace(current_specimen=specimen)
        assert DataTab._format_b_reset_with_sigma(tab) == f"{specimen.B_reset:.2f} ± --"
    specimen.REchange_temp(100, 400)
    pd.testing.assert_frame_equal(ExportManager(dataset).collect_export_data(), original)


def test_late_import_failure_rolls_back_both_runs_and_caches(dataset, monkeypatch):
    specimen = dataset["S01"]["S01"]
    specimen.REchange_temp(100, 400)
    original = ExportManager(dataset).collect_export_data()
    cache = specimen._filter_cache

    def fail():
        assert specimen.specimen1.upperTemp == specimen.specimen2.upperTemp == 300
        raise ValueError("late fit failure")

    with monkeypatch.context() as patch:
        patch.setattr(specimen, "_calculate_B_reset", fail)
        loader = TemperatureLoader(dataset)
        rows = pd.DataFrame([["S01", 100, 300]], columns=loader.REQUIRED_COLUMNS)
        assert loader.apply_temperatures(rows) == 0
        assert "late fit failure" in loader.failures[0]
    for obj in (specimen, specimen.specimen1, specimen.specimen2):
        assert (obj.lowerTemp, obj.upperTemp) == (100, 400)
    assert specimen._filter_cache is cache
    pd.testing.assert_frame_equal(ExportManager(dataset).collect_export_data(), original)
    specimen.REchange_temp(100, 300)
    assert specimen.n == 3 and specimen.k_prime is None


def test_optional_stat_failure_is_isolated(dataset, monkeypatch):
    import spdipr

    specimen = dataset["S01"]["S01"]
    specimen.REchange_temp(100, 400)
    assert specimen.q is not None
    monkeypatch.setattr(spdipr, "calculate_q", lambda *args: float("inf"))
    specimen.REchange_temp(100, 400)
    assert specimen.q is None
    assert specimen.g is not None and specimen.k_prime is not None


def test_invalid_manual_range_restores_both_selectors(dataset, monkeypatch):
    from unittest.mock import Mock
    from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox
    from data_tab import DataTab
    from config import LayoutConfig

    app = QApplication.instance() or QApplication([])
    specimen = dataset["S01"]["S01"]
    specimen.REchange_temp(100, 400)
    tab = SimpleNamespace(current_specimen=specimen, config=LayoutConfig,
                          specimen_combo=QComboBox(), range_up_combo=QComboBox(),
                          range_down_combo=QComboBox())
    tab.specimen_combo.addItem("S01")
    tab.populate_range_lists_from_resetdata = lambda: DataTab.populate_range_lists_from_resetdata(tab)
    tab.get_current_range_values = lambda: DataTab.get_current_range_values(tab)
    tab.populate_range_lists_from_resetdata()
    tab.range_up_combo.setCurrentText("100°C")
    warning = Mock()
    monkeypatch.setattr(QMessageBox, "warning", warning)
    DataTab._execute_range_update(tab)
    warning.assert_called_once()
    assert tab.get_current_range_values() == (400, 100)
    assert (specimen.lowerTemp, specimen.upperTemp) == (100, 400)
