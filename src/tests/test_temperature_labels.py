"""Check label placement using the rendered extents of the desktop panels."""

import numpy as np
import pytest

from .test_reset_workflow import dataset


def _render(sample, index, size):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from data_tab import DataTab
    from temperature_labels import TemperatureLabels

    fig, _ = DataTab._build_plot(sample, index, {}, (size, size, 100))
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    ax = fig.axes[0]
    layout = next(a for a in ax.artists if isinstance(a, TemperatureLabels))
    labels = [t for t in layout.labels.values() if t.get_visible()]
    boxes = [t.get_window_extent(canvas.get_renderer()) for t in labels]
    for i, box in enumerate(boxes):
        assert ax.bbox.contains(*box.min) and ax.bbox.contains(*box.max)
        assert not any(box.overlaps(other) for other in boxes[:i])
        for line in ax.lines:
            if line.get_visible() and line.get_alpha() != 0:
                path = line.get_transform().transform_path(line.get_path())
                assert not path.intersects_bbox(box.padded(1), filled=False)
    return layout.points, [t.get_text() for t in labels]


@pytest.mark.parametrize("index, column", [(2, 1), (3, 2)])
def test_dominant_projection_keeps_both_ends(dataset, monkeypatch, index, column):
    sample = dataset["S01"]["S01"]
    run = (sample.specimen1, sample.specimen2)[index - 2]
    points = run.Zplotdata.copy()
    points[:, 0] = np.linspace(-0.05, -0.01, len(points))
    points[:, 3 - column] = -0.03
    points[:, column] = np.linspace(-2.5, -0.2, len(points))
    monkeypatch.setattr(run, "Zplotdata", points)
    for size in (3.5, 6):
        anchors, names = _render(sample, index, size)
        np.testing.assert_array_equal(anchors, points[:, [0, column]])
        assert names[0] == "NRM" and names[-1] == "580"
        assert len(names) > 2
        assert set(names[1:]) <= {f"{t:g}" for t in run.IZZI.temp_step}


def test_reset_offsets_dense_steps(dataset, monkeypatch):
    sample = dataset["S01"]["S01"]
    monkeypatch.setattr(sample, "reset_arai_x", np.array([0, .02, .04, .05, .2, .45, .58]) * 1e-6)
    monkeypatch.setattr(sample, "reset_arai_y", np.array([1, .97, .95, .93, .7, .5, .4]) * 1e-6)
    _, names = _render(sample, 0, 6)
    assert names == ["100", "200", "300", "400", "500", "580"]
