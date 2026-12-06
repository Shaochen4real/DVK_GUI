"""The reported RESET quantities can be computed without a GUI."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reset_metrics import slope_ratio, twice_sigma


def test_metrics_preserve_precision_and_sign_for_export():
    assert slope_ratio(1, -3) == -1 / 3
    assert slope_ratio(0, 2) == 0
    assert twice_sigma(0.123456) == 0.246912
    assert twice_sigma(-1) == -2


@pytest.mark.parametrize("invalid", [None, float("nan"), float("inf"), 1j, "1"])
def test_unavailable_inputs_return_none(invalid):
    assert slope_ratio(invalid, 1) is None
    assert slope_ratio(1, invalid) is None
    assert twice_sigma(invalid) is None


def test_unrepresentable_results_return_none():
    assert slope_ratio(1, 0) is None
    assert slope_ratio(1e308, 1e-308) is None
    assert twice_sigma(1e308) is None
