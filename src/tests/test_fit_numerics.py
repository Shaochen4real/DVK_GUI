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


@pytest.mark.parametrize("explicit", [False, True])
def test_import_preserves_si_moments_and_small_differences(tmp_path, explicit):
    moments = [1.234567891234567e-6, 1.234567890123456e-6, 8.987654321e-7, 5.123456789e-7]
    rows = ["specimen,treatment,treatment_type,moment,lab_f,dec_s,inc_s"]
    for i, moment in enumerate(moments):
        rows.append(f"S01,{100*i},T,{moment},50,0,0")
        if explicit and i:
            rows.append(f"S01,{100*i}.1,T,{moments[0]},50,0,0")
    path = tmp_path / "precise.csv"
    path.write_text("\n".join(rows).replace("1.234567891234567e-06", "0.000001234567891234567"), encoding="utf-8")
    sample = mq.load_reset(str(path), str(path))["S01"]["S01"]
    for specimen in (sample.specimen1, sample.specimen2):
        np.testing.assert_array_equal(specimen.IZZI.NRM.to_numpy(), moments)
        assert specimen.IZZI.PTRM.iloc[1] == moments[0] - moments[1]


def test_unit_labelled_examples():
    from menu_manager import TemperatureLoader

    folder = Path(__file__).resolve().parents[2] / "examples"
    data = mq.load_reset(*(str(folder / name) for name in ("R1.csv", "R2.csv", "lab_field.csv")))
    sample = data["S01"]["S01"]
    assert sample.specimen1.NRM0 == 1e-6
    assert sample.specimen2.NRM0 == 1.18e-6
    loader = TemperatureLoader(data)
    assert loader.apply_temperatures(loader.load_from_file(str(folder / "temperatures.csv"))) == 1
    assert sample.B_reset == pytest.approx(44.84326628)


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
