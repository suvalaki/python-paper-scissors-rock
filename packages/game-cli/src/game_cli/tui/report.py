"""Retain the engine's finalized report when process control is re-raised."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, override

from game_cli.callbacks.events import GameCallbackEvent
from game_engine.callbacks.events import SessionEnded
from game_engine.contracts.callbacks.base import Callback

if TYPE_CHECKING:
    from game_cli.game import Record
    from game_engine.runtime.results import RunReport


class SessionReport[ActionT: Hashable](Callback[GameCallbackEvent[ActionT]]):
    def __init__(self) -> None:
        self.report: RunReport[Record[ActionT]] | None = None

    @override
    def on_event(self, event: GameCallbackEvent[ActionT], /) -> None:
        if isinstance(event, SessionEnded):
            self.report = event.report
