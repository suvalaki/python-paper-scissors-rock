"""Compose interchangeable widget views over the same typed matrix models."""

from collections.abc import Hashable
from dataclasses import dataclass

from textual.widget import Widget

from game_cli.game import Observation, Outcome, Record
from game_cli.tui.base import TuiView


@dataclass(frozen=True, slots=True)
class TuiViews[ActionT: Hashable]:
    game: TuiView[Observation[ActionT], Widget]
    history: TuiView[tuple[Record[ActionT], ...], Widget]
    status: TuiView[Outcome[ActionT], Widget]
