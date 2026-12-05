"""The spectator widget specializes the shared public-progress view."""

from collections.abc import Hashable
from typing import override

from game_cli.experience.words import counted
from game_cli.game import Observation
from game_cli.tui.text_view import TextualView
from game_cli.views.base import GameView


class WatchingProgressView[ActionT: Hashable](GameView[ActionT, str]):
    @override
    def present(self, model: Observation[ActionT], /) -> str:
        return f"Watching · {counted(model.state.completed_rounds, 'completed round')}."


class TuiSpectatorGameView[ActionT: Hashable](TextualView[Observation[ActionT]]):
    def __init__(self) -> None:
        super().__init__(WatchingProgressView(), "Watching", "game-view")
