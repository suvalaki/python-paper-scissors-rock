"""A spectator game view presents public progress without asking for input."""

from collections.abc import Hashable
from typing import override

from game_cli.game import Observation
from game_cli.views.base import GameView


class PlainSpectatorGameView[ActionT: Hashable](GameView[ActionT, str]):
    @override
    def present(self, model: Observation[ActionT], /) -> str:
        return f"Watching · {model.state.completed_rounds} completed rounds.\nUse Pause, Resume, Step or Stop."
