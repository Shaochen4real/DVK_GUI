"""Explore paired RESET temperature windows without changing the active fit."""

from copy import copy
from dataclasses import dataclass, replace
import math

import numpy as np


@dataclass(frozen=True)
class Window:
    lower: float
    upper: float
    steps: int
    n: int
    field: float
    sigma: float | None
    beta: float | None
    frac: float | None
    q: float | None
    drift: float | None = None
    neighbors: int = 0
    scat: int | None = None
    cal: float | None = None


def shared_steps(specimen):
    temps = np.asarray(specimen.unidata["Temperature"], dtype=float)
    return tuple(map(float, np.unique(temps[np.isfinite(temps)])))


def _finite(value):
    return float(value) if value is not None and math.isfinite(value) else None


def scan_windows(specimen):
    """Yield a Window or None for each pair spanning >=3 distinct shared steps.

    As in REchange_temp's rollback, raw measurements are shared read-only.
    Each fit replaces derived attributes on the copies, including plot caches.
    """
    trial = copy(specimen)
    trial.specimen1 = copy(specimen.specimen1)
    trial.specimen2 = copy(specimen.specimen2)
    steps = shared_steps(trial)
    for i, low in enumerate(steps):
        for j in range(i + 2, len(steps)):
            high = steps[j]
            try:
                trial.REchange_temp(low, high)
            except (ValueError, ArithmeticError, np.linalg.LinAlgError):
                yield None
                continue
            yield Window(low, high, j - i + 1, trial.n, float(trial.B_reset),
                         _finite(trial.B_resetsigma), _finite(trial.beta),
                         _finite(trial.frac), _finite(trial.q),
                         scat=None if trial.scat is None else int(trial.scat), cal=_finite(trial.cal))


def rank_windows(steps, windows):
    """Measure sensitivity before display filtering, so hiding a fit never improves stability."""
    index = {t: i for i, t in enumerate(steps)}
    grid = {(index[w.lower], index[w.upper]): w for w in windows if w is not None}
    ranked = []
    for (i, j), w in grid.items():
        changes = [abs(grid[key].field - w.field)
                   for key in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1))
                   if key in grid]
        ranked.append(replace(w, drift=max(changes, default=None), neighbors=len(changes)))
    return sorted(ranked, key=lambda w: (math.inf if w.drift is None else w.drift,
                                        -w.steps, w.lower))


def search_windows(specimen):
    """Return all valid windows in sensitivity order. No Qt dependencies."""
    return rank_windows(shared_steps(specimen), scan_windows(specimen))
