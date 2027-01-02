"""Exercise the embedded plots in logical and physical pixels."""

import numpy as np
import pytest

from .test_reset_workflow import dataset


@pytest.fixture
def app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_replacing_figure_preserves_screen_scaling(app):
    from matplotlib.figure import Figure
    from mpl_canvas import MplCanvas

    canvas = MplCanvas()
    canvas.resize(414, 360)
    for scale in (1.5, 2, 1):
        # Exercise the same ratio transition QtAgg uses on a screen change.
        canvas._set_device_pixel_ratio(scale)
        assert canvas.figure.dpi == pytest.approx(100 * scale)
        canvas.fig = canvas.figure = Figure(dpi=90)
        canvas.figure.set_canvas(canvas)
        canvas.ax = canvas.figure.add_subplot()
        canvas.resize_figure_to_widget()
        np.testing.assert_allclose(canvas.fig.get_size_inches(), [4.14, 3.6])
        np.testing.assert_allclose(canvas.fig.bbox.size, [414 * scale, 360 * scale])
    canvas.close()


def test_empty_plot_logos_follow_data_and_window_size(app, dataset):
    from PySide6.QtCore import Qt
    from data_tab import DataTab

    tab = DataTab(None)
    tab.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    try:
        tab.show()
        for width, height in ((1200, 720), (960, 600)):
            tab.resize(width, height)
            app.processEvents()
            assert tab._empty_plots.isVisible() and not tab._scroll_area.isVisible()
            image = tab._empty_plots.grab().toImage()
            w, h = image.width(), image.height()
            # The DVK square has a dark upper band. The PPML mark has black ink.
            assert image.pixelColor(w // 2, h // 2 - min(w, h) // 8).blue() < 150
            assert any(image.pixelColor(x, y).lightness() < 50
                       for x in range(w - min(w, h) // 5, w, 3)
                       for y in range(0, min(w, h) // 5, 3))
        tab.set_resetdata(dataset)
        assert tab._scroll_area.isVisible() and not tab._empty_plots.isVisible()
        tab.set_resetdata(None)
        assert tab._empty_plots.isVisible() and not tab._scroll_area.isVisible()
    finally:
        tab.close()


def test_fit_zoom_and_plot_labels(app, dataset):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from data_tab import DataTab

    tab = DataTab(None)
    tab.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)

    def wait_for_layout():
        # Initial paint can outlast the resize debounce on a busy test runner.
        for _ in range(100):
            QTest.qWait(20)
            expected = tab._calculate_scroll_content_size(*tab._calculate_fixed_plot_size())
            if (not tab._resize_debounce_timer.isActive()
                    and tab._scroll_content.width() == expected[0]):
                app.processEvents()
                return
        pytest.fail("Plot grid did not settle after resizing")

    try:
        tab.set_resetdata(dataset)
        tab.resize(1200, 720)
        tab.show()
        wait_for_layout()
        initial = tab._scroll_content.width()
        assert initial <= tab._scroll_area.viewport().width()
        tab._on_width_ratio_change(1)
        assert tab._scroll_content.width() > initial
        tab._fit_plot_width()
        assert tab._scroll_content.width() == initial
        tab.resize(1050, 640)
        wait_for_layout()
        assert tab._scroll_content.width() < initial
        assert tab._scroll_content.width() <= tab._scroll_area.viewport().width()

        tab.current_specimen = dataset["S01"]["S01"]
        tab.update_plots_from_resetdata()
        app.processEvents()
        tab.resize(1000, 600)
        wait_for_layout()
        for i, canvas in enumerate(tab.canvases):
            assert hasattr(canvas.fig, "auto_layout")
            renderer = canvas.get_renderer()
            bounds = canvas.figure.bbox
            if i < 2:
                for label in (canvas.ax.xaxis.label, canvas.ax.yaxis.label):
                    box = label.get_window_extent(renderer)
                    assert bounds.contains(box.x0, box.y0)
                    assert bounds.contains(box.x1, box.y1)
            elif i >= 4:
                legend = canvas.ax.get_legend().get_window_extent(renderer)
                ticks = canvas.ax.get_xticklabels()
                assert max(t.get_window_extent(renderer).y1 for t in ticks) < legend.y0
    finally:
        tab.close()


def test_responsive_grid_keeps_plot_order_and_fits_width(app, dataset):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from data_tab import DataTab

    tab = DataTab(None)
    tab.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    try:
        tab.set_resetdata(dataset)
        tab.show()
        for width, columns in ((840, 1), (1800, 3), (1200, 2), (840, 1)):
            tab.resize(width, 760)
            app.processEvents()
            QTest.qWait(150)
            app.processEvents()
            assert tab._grid_columns == columns
            assert tab._scroll_area.horizontalScrollBar().maximum() == 0
            grid = tab._scroll_content.layout()
            assert [group.title() for group in tab._plot_groups[2:]] == [
                "Zijderveld · NRM", "Zijderveld · CoRM", "Equal area · NRM", "Equal area · CoRM",
            ]
            for index, group in enumerate(tab._plot_groups):
                assert grid.itemAtPosition(*divmod(index, columns)).widget() is group
            if width == 840:
                assert tab._compact_header
            elif width == 1800:
                assert not tab._compact_header
    finally:
        tab.close()
