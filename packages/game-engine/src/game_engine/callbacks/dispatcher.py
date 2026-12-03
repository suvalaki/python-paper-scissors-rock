"""Ordinary observer failures are bounded and do not change operation results."""

from typing import override

from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.callbacks.errors import exception_text
from game_engine.contracts.callbacks.base import Callback, Callbacks
from game_engine.domain.outcomes import Failure, FailureKind
from game_engine.domain.validation import require_count


class CallbackDispatcher[EventT](Callbacks[EventT]):
    """Fixed synchronous observers receive read-only driver events in registration order."""

    def __init__(
        self, callbacks: tuple[Callback[EventT], ...], failure_limit: int = 32
    ) -> None:
        require_count(failure_limit, minimum=1, name="callback failure limit")
        self._callbacks = callbacks
        self._limit = failure_limit
        self._failures: list[Failure] = []
        self._dropped = 0

    @override
    def publish(self, event: EventT, /) -> None:
        control: BaseException | None = None
        for callback in self._callbacks:
            try:
                callback.on_event(event)
            except Exception as error:
                self._record(callback, event, error)
            except BaseException as error:
                # Finish fan-out so correlation observers can close their spans.
                self._record(callback, event, error)
                if control is None:
                    control = error
        if control is not None:
            raise control

    def _record(
        self, callback: Callback[EventT], event: EventT, error: BaseException
    ) -> None:
        if len(self._failures) >= self._limit:
            self._dropped += 1
            return
        message = f"{type(callback).__name__} on {type(event).__name__}: {exception_text(error)}"
        self._failures.append(Failure(FailureKind.CALLBACK, message[:1024]))

    @override
    def diagnostics(self) -> CallbackDiagnostics:
        return CallbackDiagnostics(tuple(self._failures), self._dropped)
