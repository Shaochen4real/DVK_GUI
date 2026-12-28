"""Regression checks for RESET intensity and directional calculations."""

from pathlib import Path
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import reset_model as mq
import spdipr
from numpy_utils import linregress


def test_horizontal_moment_loss_recovers_lab_field(tmp_path):
    path = tmp_path / "horizontal.csv"
    pd.DataFrame({
        "specimen": "S01", "treatment": [0, 100, 200, 300], "treatment_type": "T",
        "moment": [1, 1, .75, .5], "lab_f": 50, "dec_s": 0, "inc_s": 0,
    }).to_csv(path, index=False)
    sample = mq.load_reset(str(path), str(path))["S01"]["S01"]
    np.testing.assert_allclose(sample.reset_arai_x / sample.R2TTRM, [0, 0, .25, .5])
    assert sample.B_reset == pytest.approx(50)


def test_single_step_is_rejected_before_changing_specimen_bounds():
    sample = mq.Specimen.__new__(mq.Specimen)
    sample.specimen_name = "S01"
    sample.IZZI = pd.DataFrame({"temp_step": [100, 200, 300]})
    sample.lowerTemp, sample.upperTemp = 100, 300
    with pytest.raises(ValueError, match="two distinct"):
        sample.change_temp(None, lowerTemp=150, upperTemp=250)
    assert (sample.lowerTemp, sample.upperTemp) == (100, 300)


def test_two_points_have_a_slope_but_no_residual_uncertainty():
    with np.errstate(all="raise"):
        slope, error, field, field_error, mean = mq.calculate_int([[1, 6], [3, 2]], 50)
        fit = linregress([1, 3], [6, 2])
    assert (slope, field) == (-2, 100)
    assert error is field_error is fit.stderr is fit.pvalue is None
    np.testing.assert_allclose(mean, [2, 4])


@pytest.mark.parametrize(("x", "y"), [
    ([1], [2]),
    ([1, 1], [1, 2]),
    ([1, 2], [1, 1]),
    ([1, np.inf], [1, 2]),
    ([1, 2, 3], [3, np.nan, 1]),
    ([1, 1, 1], [1, 2, 3]),
    ([1, 2, 3], [1, 1, 1]),
    ([1, 2, 3], [1, 2, 1]),
    ([1, 2, 3], [1, 2j, 3]),
    ([1, 2, 3], [1e308, 0, -1e308]),
])
def test_invalid_arai_data_cannot_fall_back_to_an_old_or_nrm_fit(x, y):
    sample = mq.Resetspecimen.__new__(mq.Resetspecimen)
    sample.RESETlabB, sample.Reset_anisf = 50, 1
    sample.NRMK, sample.NRMKerror = -1, 0.1
    sample.select_reset_arai_x, sample.select_reset_arai_y = [1, 2, 3], [4, 3, 1]
    sample._calculate_B_reset()
    assert sample.B_reset > 0 and sample.B_resetsigma > 0
    sample.select_reset_arai_x, sample.select_reset_arai_y = x, y
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sample._calculate_B_reset()
    for key in ("B_reset", "B_resetsigma", "B_resetup", "B_resetdown", "kbanc", "kline", "cal"):
        assert getattr(sample, key) is None


def test_exact_line_has_zero_scatter_and_undefined_quality_factor():
    x, y = [0, 1, 2], [6, 4, 2]
    fit = spdipr.perform_york_regression(x, y)
    assert (fit["slope"], fit["sigma"], fit["beta"]) == (-2, 0, 0)
    with pytest.raises(ValueError, match="zero slope uncertainty"):
        spdipr.calculate_q(x, y)


def test_rank_one_orientation_tensor_has_real_finite_direction():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        vectors = np.outer([1, 2, 3], [0.11, 0.31, -0.23])
        mad = spdipr.calculate_mad(vectors, [0, 1, 2], 0, 2)
        dang = spdipr.calculate_dang(vectors, [0, 1, 2], 0, 2)
    np.testing.assert_allclose(list(mad.values()), 0, atol=2e-6)
    assert np.isfinite(dang)
