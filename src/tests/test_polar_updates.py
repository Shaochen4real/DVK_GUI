"""Equal-area plots show directions and confidence regions without a mean marker."""

import os
from pathlib import Path
import sys

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mqPintGUI as mq


def test_equal_area_reuses_artists_across_missing_and_reversed_directions():
    sample = mq.Specimen.__new__(mq.Specimen)
    sample.dec_range = sample.inc_range = None
    sample.fisher_dec = sample.fisher_inc = sample.a95 = None
    fig, _ = mq.upt.subplots(proj="polar")
    mq.plt.close(fig)
    ax = fig.axes[0]
    update = sample._eqplot(ax=ax)
    down, up, path = ax.lines[:3]
    direction_handles = tuple(ax.collections)
    assert [c.get_label() for c in direction_handles] == ["Down", "Up"]

    sample.dec_range, sample.inc_range = [10, 20], [5, -5]
    sample.fisher_dec, sample.fisher_inc, sample.a95 = 15, 1, 15
    update()
    assert tuple(ax.collections) == direction_handles
    regions = tuple(ax.patches)
    assert len(regions) == 2 and all(p.get_visible() for p in regions)
    np.testing.assert_allclose(path.get_xdata(), np.radians([10, 20]))
    np.testing.assert_allclose(down.get_ydata(), mq.EqualArea([5]))
    np.testing.assert_allclose(up.get_ydata(), mq.EqualArea([-5]))

    sample.dec_range = sample.inc_range = None
    sample.fisher_dec = sample.fisher_inc = sample.a95 = None
    update()
    assert all(len(p.get_xdata()) == 0 for p in (down, up, path))
    assert not any(p.get_visible() for p in regions)

    sample.dec_range, sample.inc_range = [90], [-45]
    sample.fisher_dec, sample.fisher_inc, sample.a95 = 90, -45, 5
    update()
    assert tuple(ax.collections) == direction_handles
    assert tuple(ax.patches) == regions
    assert [p.get_visible() for p in regions] == [False, True]
    assert len(down.get_xdata()) == 0 and len(up.get_xdata()) == 1
    fig.canvas.draw()
