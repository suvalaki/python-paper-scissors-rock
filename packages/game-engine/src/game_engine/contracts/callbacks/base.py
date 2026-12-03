"""Consumers of application event unions can also observe engine events."""

from abc import abstractmethod
from typing import Protocol

from game_engine.callbacks.diagnostics import CallbackDiagnostics


class Callback[EventT](Protocol):
    """Observe synchronously; the dispatcher owns fault isolation and fan-out."""

    @abstractmethod
    def on_event(self, event: EventT, /) -> None: ...


class Callbacks[EventT](Protocol):
    """Publish with isolated ordinary observer errors and bounded diagnostics.

    Implementations preserve process-control exceptions after fan-out. Use the
    supplied dispatcher when registering individual callbacks or logging sinks.
    """

    @abstractmethod
    def publish(self, event: EventT, /) -> None: ...

    @abstractmethod
    def diagnostics(self) -> CallbackDiagnostics: ...
