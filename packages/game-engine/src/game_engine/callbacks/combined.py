"""Compose publishers while preserving bounded diagnostics and control flow."""

from typing import TYPE_CHECKING, override

from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.contracts.callbacks.base import Callback, Callbacks

if TYPE_CHECKING:
    from game_engine.domain.outcomes import Failure


class PublisherCallback[EventT](Callback[EventT]):
    def __init__(self, publisher: Callbacks[EventT]) -> None:
        self._publisher = publisher

    @override
    def on_event(self, event: EventT, /) -> None:
        self._publisher.publish(event)


class CombinedCallbacks[EventT](Callbacks[EventT]):
    def __init__(self, publishers: tuple[Callbacks[EventT], ...]) -> None:
        self._publishers = publishers
        self._dispatcher = CallbackDispatcher(
            tuple(PublisherCallback(publisher) for publisher in publishers)
        )

    @override
    def publish(self, event: EventT, /) -> None:
        self._dispatcher.publish(event)

    @override
    def diagnostics(self) -> CallbackDiagnostics:
        own = self._dispatcher.diagnostics()
        failures: list[Failure] = list(own.failures)
        total = own.total_failures
        for publisher in self._publishers:
            snapshot = publisher.diagnostics()
            total += snapshot.total_failures
            failures.extend(snapshot.failures[: max(0, 32 - len(failures))])
        return CallbackDiagnostics(tuple(failures), total - len(failures))
