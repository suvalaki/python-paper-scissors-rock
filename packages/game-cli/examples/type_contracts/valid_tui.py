"""Typed message transport preserves the screen's action identity."""

from game_cli.tui.application import MatrixTui
from game_cli.tui.presentation import TuiPresentationFactory


def matching(app: MatrixTui[int]) -> TuiPresentationFactory[int]:
    return TuiPresentationFactory[int](app.source, app)
