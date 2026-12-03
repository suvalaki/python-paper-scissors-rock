"""Convert component exceptions into typed runtime failure categories."""

from collections.abc import Callable

from game_engine.callbacks.errors import exception_text
from game_engine.domain.errors import InvalidActionError
from game_engine.domain.outcomes import Failure, FailureKind


class ComponentError(Exception):
    """Internal control flow retains a structured failure without losing progress."""

    def __init__(self, failure: Failure) -> None:
        super().__init__(failure.message)
        self.failure = failure


def call_component[ResultT](
    kind: FailureKind, operation: Callable[[], ResultT]
) -> ResultT:
    """Catch ordinary component errors, preserving process-control exceptions."""
    try:
        return operation()
    except InvalidActionError as exc:
        raise ComponentError(
            Failure(FailureKind.INVALID_ACTION, exception_text(exc))
        ) from exc
    except Exception as exc:
        raise ComponentError(Failure(kind, exception_text(exc))) from exc
