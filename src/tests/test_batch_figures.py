"""Focused checks for the desktop specimen and figure controls."""

from copy import deepcopy
from types import SimpleNamespace

from .test_reset_workflow import dataset


def test_batch_selection_and_output_names(tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox
    from config import LayoutConfig
    from figure_export import FigureExportDialog, export_figures

    app = QApplication.instance() or QApplication([])
    window = QMainWindow()
    names = ["A/B", "Skip", "A:B"]
    data = {name: {name: object()} for name in names}
    window.resetclass = type("Samples", (dict,), {"siteslist": dict.keys})(data)
    saved = []
    window.data_tab = SimpleNamespace(
        plot_titles=LayoutConfig.PLOT_TITLES,
        save_specimen_plot=lambda *args: saved.append(args),
    )

    def choose(dialog):
        assert dialog.format_box.currentText() == "PNG"
        assert dialog.summary.text() == "18 figures"
        dialog.specimens.items.item(1).setCheckState(Qt.CheckState.Unchecked)
        dialog.figures.set_all(Qt.CheckState.Unchecked)
        assert not dialog.choose.isEnabled()
        for index in (0, 4):
            dialog.figures.items.item(index).setCheckState(Qt.CheckState.Checked)
        assert dialog.summary.text() == "4 figures"
        dialog.format_box.setCurrentText("SVG")
        return 1

    monkeypatch.setattr(FigureExportDialog, "exec", choose)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    export_figures(window)
    assert [(sample, index) for sample, index, path in saved] == [
        (data[name][name], index) for name in ("A/B", "A:B") for index in (0, 4)
    ]
    assert len({path.name for _, _, path in saved}) == 4
    assert {path.parent.name for _, _, path in saved} == {"A_B", "A_B_2"}
    assert all(path.parent.parent == tmp_path / "DVK Figures" and path.suffix == ".svg"
               for _, _, path in saved)
    from openpyxl import load_workbook
    book = load_workbook(tmp_path / "DVK Figures" / "Specimen Summary.xlsx")
    sheet = book.active
    assert [cell.value for cell in sheet["A"]] == ["Specimen", "A/B", "A:B"]
    assert [cell.hyperlink.target for row in sheet.iter_rows() for cell in row if cell.hyperlink] == [
        path.relative_to(tmp_path / "DVK Figures").as_posix() for _, _, path in saved
    ]
    book.close()
    saved.clear()
    def single(dialog):
        dialog.figures.set_all(Qt.CheckState.Unchecked)
        dialog.figures.items.item(1).setCheckState(Qt.CheckState.Checked)
        return 1
    monkeypatch.setattr(FigureExportDialog, "exec", single)
    export_figures(window)
    assert len(saved) == 3
    assert all(path.parent == tmp_path / "DVK Figures (2)" for _, _, path in saved)
    window.close()


def test_apply_selected_range_to_compatible_specimens(dataset, monkeypatch):
    from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
    from data_tab import DataTab

    app = QApplication.instance() or QApplication([])
    window = QMainWindow()
    tab = DataTab(window)
    first = deepcopy(dataset["S01"]["S01"])
    first.REchange_temp(100, 400)
    second = deepcopy(first)
    second.REchange_temp(0, 580)
    missing = deepcopy(second)
    missing.alltemps = [0, 100, 200, 580]
    data = {"S01": {"S01": first}, "S02": {"S02": second}, "S03": {"S03": missing}}
    tab.resetclass = type("Samples", (dict,), {"siteslist": dict.keys})(data)
    tab.current_specimen = first
    tab.populate_range_lists_from_resetdata()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    skipped = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: skipped.append(box.detailedText()))
    tab.apply_range_to_all()
    assert tab.current_specimen is first
    assert (second.lowerTemp, second.upperTemp) == (100, 400)
    assert (missing.lowerTemp, missing.upperTemp) == (0, 580)
    assert len(skipped) == 1 and "S03" in skipped[0]
    tab.close()
    window.close()
