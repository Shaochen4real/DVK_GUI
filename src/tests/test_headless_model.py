"""Exercise the public analysis API with all GUI dependencies unavailable."""

from pathlib import Path
import subprocess
import sys


def test_analysis_without_gui(tmp_path):
    # Other tests may already have imported Qt or plotting libraries.
    subprocess.run(
        [sys.executable, "-m", "src.tests.test_headless_model", str(tmp_path)],
        cwd=Path(__file__).resolve().parents[2],
        check=True,
    )


if __name__ == "__main__":
    for package in ("PySide6", "PyQt6", "matplotlib", "ultraplot"):
        sys.modules[package] = None

    import numpy as np
    from src import reset_model
    from .reset_inputs import write_rounds

    paths = write_rounds(Path(sys.argv[1]))
    specimen = reset_model.load_reset(*paths)["S01"]["S01"]

    # Keep full precision for statistics used by batch filters.
    specimen.REchange_temp(100, 400)
    np.testing.assert_allclose(
        [specimen.B_reset, specimen.B_resetsigma, specimen.kbanc, specimen.addk,
         specimen.R1dang, specimen.R2mad_free, specimen.q, specimen.f, specimen.g, specimen.fvds],
        [44.8432662785135, 0.9036858911774872, -0.89686532557027,
         -1.1524549538872195, 3.4009392478753964, 2.96462057844041,
         16.355917565058686, .5034833760070025, .6546513099525371, .5171646410295762],
        rtol=1e-8,
    )
    specimen.REchange_temp(100, 200)
    np.testing.assert_allclose(specimen.B_reset, 46.6809815052457)
    assert specimen.B_resetsigma is specimen.R1dang is specimen.R2mad_free is None
