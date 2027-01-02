"""Focused checks for the desktop specimen and figure controls."""

from copy import deepcopy
from types import SimpleNamespace

from .test_reset_workflow import dataset


def test_cal_in_results_and_exported_tables(dataset, tmp_path):
    import numpy as np
    import pandas as pd
    import pytest
    from openpyxl import load_workbook
    from PySide6.QtWidgets import QApplication
    from config import LayoutConfig
    from data_tab import DataTab
    from figure_export import _write_summary
    from menu_manager import ExportManager

    app = QApplication.instance() or QApplication([])
    tab = DataTab(None)
    sample = tab.current_specimen = dataset["S01"]["S01"]
    output = ExportManager(dataset)
    field = tab.filter_inputs[LayoutConfig.TOP_PARAMETER_ATTRS.index("cal")]
    try:
        grid = field.parentWidget().layout()
        assert grid.itemAtPosition(2, 1).widget() is field
        sample.REchange_temp(100, 400)
        tab.update_parameters_from_resetdata()
        expected = np.corrcoef(sample.select_reset_arai_x, sample.select_reset_arai_y)[0, 1] ** 2
        assert expected == pytest.approx(.9991879508252317)
        assert sample.cal == pytest.approx(expected) and field.text() == "0.9992"
        path = tmp_path / "results.csv"
        output.export_to_csv(path, output.collect_export_data())
        assert pd.read_csv(path).iloc[0]["CAL"] == pytest.approx(expected, abs=1e-12)
        title = LayoutConfig.PLOT_TITLES[0]
        _write_summary(tmp_path, dataset, {"S01": {title: "S01.svg"}}, [title])
        book = load_workbook(tmp_path / "Specimen Summary.xlsx")
        sheet = book.active
        col = [cell.value for cell in sheet[1]].index("CAL") + 1
        assert sheet.cell(2, col).value == pytest.approx(expected, abs=1e-12)
        assert sheet.cell(2, col+1).hyperlink.target == "S01.svg"
        book.close()
        sample.REchange_temp(100, 200)
        tab.update_parameters_from_resetdata()
        assert sample.cal is None and field.text() == "--"
        assert output.collect_export_data().iloc[0]["CAL"] == ""
    finally:
        tab.close()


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
        assert dialog.figures.items.count() == 7
        assert dialog.figures.checked_rows() == list(range(6))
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
        dialog.figures.items.item(6).setCheckState(Qt.CheckState.Checked)
        return 1
    monkeypatch.setattr(FigureExportDialog, "exec", single)
    export_figures(window)
    assert len(saved) == 3
    assert all(index == 6 and path.name.endswith("_Combined.png") for _, index, path in saved)
    assert all(path.parent == tmp_path / "DVK Figures (2)" for _, _, path in saved)
    window.close()


def test_combined_layout_and_zijderveld_scale(dataset, monkeypatch):
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from PySide6.QtWidgets import QApplication
    from data_tab import DataTab

    app = QApplication.instance() or QApplication([])
    tab = DataTab(None)
    sample = dataset["S01"]["S01"]
    # Exercise both tall and wide asymmetric projections.
    for specimen, column in ((sample.specimen1, 0), (sample.specimen2, 2)):
        points = specimen.Zplotdata.copy()
        points[:, column] = np.linspace(-1e-4, 0, len(points))
        monkeypatch.setattr(specimen, "Zplotdata", points)
    styles = deepcopy(tab.plot_styles)
    fig = tab._build_combined_plot(sample)
    try:
        canvas = FigureCanvasAgg(fig)
        canvas.draw()
        renderer = canvas.get_renderer()
        np.testing.assert_allclose(fig.get_size_inches() * 25.4, [210, 297])
        assert len(fig.axes) == 6
        assert tab.plot_styles == styles
        letters = [t for t in fig.texts if t.get_text() in list("ABCDEF")]
        assert [t.get_text() for t in letters] == list("ABCDEF")
        assert [t.get_text() for t in fig.texts if " · " in t.get_text()] == [
            "Zijderveld · NRM", "Zijderveld · CoRM", "Equal area · NRM", "Equal area · CoRM",
        ]
        for letter, ax in zip(letters, fig.axes):
            box = letter.get_window_extent(renderer)
            assert box.y0 > ax.bbox.y1 and box.x1 < ax.bbox.x0
            assert fig.bbox.contains(*box.min) and fig.bbox.contains(*box.max)
        for ax in fig.axes[4:]:
            legend = ax.get_legend().get_window_extent(renderer)
            assert legend.y0 > max(t.get_window_extent(renderer).y1 for t in ax.get_xticklabels())
        boxes = [ax.get_position() for ax in fig.axes]
        for i in (0, 2, 4):
            assert boxes[i].x1 < boxes[i+1].x0
            if i:
                assert boxes[i].y1 < boxes[i-2].y0
        for ax in fig.axes[2:4]:
            step = np.diff(ax.get_xticks())[0]
            np.testing.assert_allclose(np.diff(ax.get_yticks()), step)
            for limits, spine in ((ax.get_xlim(), "bottom"), (ax.get_ylim(), "left")):
                np.testing.assert_allclose(np.mean(limits), np.mean(ax.spines[spine].get_bounds()), atol=1e-15)
            origin, x, y = ax.transData.transform([(0, 0), (step, 0), (0, step)])
            np.testing.assert_allclose(np.linalg.norm(x-origin), np.linalg.norm(y-origin))
    finally:
        fig.clear()
        tab.close()


def test_combined_export_preserves_a4_page(dataset, tmp_path):
    import xml.etree.ElementTree as ET
    import numpy as np
    from PIL import Image
    from PySide6.QtWidgets import QApplication
    from data_tab import DataTab

    app = QApplication.instance() or QApplication([])
    tab = DataTab(None)
    try:
        sample = dataset["S01"]["S01"]
        index = len(tab.plot_titles)
        tab.save_specimen_plot(sample, index, tmp_path / "combined.png")
        with Image.open(tmp_path / "combined.png") as image:
            assert image.size == (2480, 3508)
            np.testing.assert_allclose(image.info["dpi"], [300, 300], atol=0.01)
        tab.save_specimen_plot(sample, index, tmp_path / "combined.svg")
        page = ET.parse(tmp_path / "combined.svg").getroot()
        points = np.array([float(page.get(key).removesuffix("pt")) for key in ("width", "height")])
        np.testing.assert_allclose(points * 25.4 / 72, [210, 297])
    finally:
        tab.close()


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
