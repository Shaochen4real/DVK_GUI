"""Check figure allocation throughout the two-round model lifecycle."""

from unittest.mock import patch

import pytest

from .test_reset_workflow import dataset


@pytest.fixture(scope="module", autouse=True)
def subplots():
    # Install before the module-scoped dataset fixture builds either round.
    import mqPintGUI as mq

    with patch.object(mq.upt, "subplots", wraps=mq.upt.subplots) as create:
        yield create


def test_model_only_creates_requested_figures(dataset, subplots):
    from matplotlib.figure import Figure

    specimen = dataset["S01"]["S01"]
    subplots.assert_not_called()
    specimen.REchange_temp(100, 400)
    subplots.assert_not_called()

    names = ("Rresetplot", "R1R2MTchange", "R1zplot", "R2zplot", "R1eqplot", "R2eqplot")
    figures = {}
    for count, name in enumerate(names, 1):
        figure = getattr(specimen, name)
        assert isinstance(figure, Figure)
        assert getattr(specimen, name) is figure
        assert subplots.call_count == count
        figures[name] = figure

    specimen.REchange_temp(100, 500)
    assert subplots.call_count == len(names)
    for obj in (specimen, specimen.specimen1, specimen.specimen2):
        assert not any(isinstance(value, Figure) for value in vars(obj).values())
    assert specimen.R1zplot is not figures["R1zplot"]
    assert specimen.Rresetplot is not figures["Rresetplot"]
