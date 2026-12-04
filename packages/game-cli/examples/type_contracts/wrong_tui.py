"""Expected static failure: the screen cannot consume another action type."""

from game_cli.tui.application import MatrixTui
from game_cli.tui.presentation import TuiPresentationFactory


def mismatched(app: MatrixTui[int]) -> TuiPresentationFactory[str]:
    return TuiPresentationFactory[str](app.source, app)
