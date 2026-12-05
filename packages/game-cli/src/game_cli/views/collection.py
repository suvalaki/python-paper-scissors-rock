"""A composed view set preserves the shared action and output types."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.views.base import GameView, HistoryView, StatusView


@dataclass(frozen=True, slots=True)
class ConsoleViews[ActionT: Hashable, ResultT]:
    game: GameView[ActionT, ResultT]
    history: HistoryView[ActionT, ResultT]
    status: StatusView[ActionT, ResultT]
