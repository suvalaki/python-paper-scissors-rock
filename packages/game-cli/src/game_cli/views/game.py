"""A reusable text game view, specialized by its declared choice labels."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.labels.base import ActionLabels
from game_cli.views.base import GameView
from game_engine.domain.state import MatrixObservation


@dataclass(frozen=True, slots=True)
class PlainGameView[ActionT: Hashable](GameView[ActionT, str]):
    labels: ActionLabels[ActionT]

    @override
    def present(self, model: MatrixObservation[ActionT], /) -> str:
        choices = ", ".join(
            f"{index}={self.labels.label(action)}"
            for index, action in enumerate(model.actions, 1)
        )
        return f"Choose {choices} (q to quit): "
