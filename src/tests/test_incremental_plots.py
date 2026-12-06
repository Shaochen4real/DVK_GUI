"""Exercise the six embedded plots with real Qt canvases and UltraPlot artists."""

from copy import deepcopy

import numpy as np

from .test_reset_workflow import dataset


def test_range_updates_reuse_all_panels(dataset, tmp_path):
    from PySide6.QtWidgets import QApplication
    from data_tab import DataTab

    app = QApplication.instance() or QApplication([])
    tab = DataTab(None)
    sample = dataset["S01"]["S01"]
    tab.current_specimen = sample
    sample.REchange_temp(100, 400)
    tab.update_plots_from_resetdata()
    app.processEvents()
    manager = tab._plot_manager
    assert manager.get_create_count() == 6
    figures = [c.fig for c in tab.canvases]
    axes = [c.ax for c in tab.canvases]
    lines = [tuple(ax.lines) for ax in axes]
    for upper in (200, 500, 400):
        sample.REchange_temp(100, upper)
        tab.update_plots_from_resetdata()
        app.processEvents()
        assert [c.fig for c in tab.canvases] == figures
        assert [tuple(c.ax.lines) for c in tab.canvases] == lines
        np.testing.assert_allclose(lines[0][1].get_xdata(), sample.select_reset_arai_x)
        np.testing.assert_allclose(lines[0][3].get_xydata(), sample.kline)
        np.testing.assert_allclose(lines[1][2].get_ydata(), sample.select_reset_arai_y)
        np.testing.assert_allclose(lines[1][3].get_ydata(), sample.select_R2Mchange)
        for i, run in enumerate((sample.specimen1, sample.specimen2)):
            np.testing.assert_allclose(lines[2+i][2].get_xydata(), run.Zplotdatarange[:, :2].astype(float))
            arrow = next(t for t in axes[2+i].texts if hasattr(t, "arrow_patch"))
            np.testing.assert_allclose(arrow.xy, run.Varrow_point)
            np.testing.assert_allclose(arrow.get_position(), run.Vtext_point)
            np.testing.assert_allclose(lines[4+i][2].get_xdata(), np.radians(np.asarray(run.dec_range, dtype=float)))
    assert manager.get_reuse_count() == 18
    tab.apply_plot_style(0, {"marksize": 11})
    assert tab.canvases[0].ax.lines[1].get_markersize() == 11
    assert [c.fig for c in tab.canvases[1:]] == figures[1:]
    tab.canvases[0].fig.savefig(tmp_path / "updated.png")
    tab.clear_all_plots()
    assert not any(manager.has_cached_figure(c) for c in tab.canvases)
    tab.update_plots_from_resetdata()
    assert manager.get_create_count() == 13
    # A different specimen with identical bounds must replace the old callbacks.
    tab.current_specimen = deepcopy(sample)
    tab.update_plots_from_resetdata()
    assert manager.get_create_count() == 19
    tab.current_specimen.REchange_temp(100, 300)
    tab.update_plots_from_resetdata()
    assert len(tab.canvases[0].ax.lines[1].get_xdata()) == 3
    tab.close()

