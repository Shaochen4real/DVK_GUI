"""Unrounded RESET quantities shared by the parameter panel and exports."""

import math
from numbers import Real


def is_finite_real(value):
    return isinstance(value, Real) and math.isfinite(value)


def slope_ratio(kbanc, addk):
    """Return Slop/HTslop, or None when the ratio is undefined."""
    if not is_finite_real(kbanc) or not is_finite_real(addk) or addk == 0:
        return None
    ratio = float(kbanc) / float(addk)
    return ratio if math.isfinite(ratio) else None


def twice_sigma(sigma):
    """Double the stored sigma in field units, preserving its sign for export."""
    if not is_finite_real(sigma):
        return None
    uncertainty = 2 * float(sigma)
    return uncertainty if math.isfinite(uncertainty) else None
