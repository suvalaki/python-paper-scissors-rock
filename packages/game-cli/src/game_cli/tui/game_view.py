"""The screen game view specializes the shared text-view adapter."""

from collections.abc import Hashable

from game_cli.game import Observation
from game_cli.labels.base import ActionLabels
from game_cli.tui.text_view import TextualView
from game_cli.views.game import PlainGameView


class TuiGameView[ActionT: Hashable](TextualView[Observation[ActionT]]):
    def __init__(self, labels: ActionLabels[ActionT]) -> None:
        super().__init__(PlainGameView(labels), "Game", "game-view")
