"""A declared no-observation implementation keeps assembly explicit."""

from typing import override

from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.contracts.callbacks.base import Callbacks


class NoCallbacks[EventT](Callbacks[EventT]):
    @override
    def publish(self, event: EventT, /) -> None:
        pass

    @override
    def diagnostics(self) -> CallbackDiagnostics:
        return CallbackDiagnostics()
