"""Bridge operation execution to callback delivery without replacing results."""

from collections.abc import Callable
from enum import Enum
from typing import override
from uuid import uuid4

from game_engine.callbacks.errors import exception_text
from game_engine.callbacks.events import (
    OperationEvent,
    OperationFailed,
    OperationFinished,
    OperationStarted,
)
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.middleware.base import (
    OperationMiddleware,
    ResultClassifier,
)
from game_engine.contracts.middleware.models import (
    Completion,
    Invocation,
    OperationScope,
)


def _ignore_result[ResultT](result: ResultT) -> None:
    pass


class CallbackMiddleware[StageT: Enum](OperationMiddleware[StageT]):
    def __init__(self, callbacks: Callbacks[OperationEvent[StageT]]) -> None:
        self._callbacks = callbacks
        self._source = uuid4()
        self._sequence = 0

    def _invocation(self, stage: StageT, scope: OperationScope) -> Invocation[StageT]:
        self._sequence += 1
        return Invocation(self._source, self._sequence, stage, scope)

    def _failed(self, invocation: Invocation[StageT], error: BaseException) -> None:
        try:
            self._callbacks.publish(
                OperationFailed(invocation, type(error).__name__, exception_text(error))
            )
        except BaseException as secondary:
            BaseException.add_note(
                error, f"Failure observer also raised {type(secondary).__name__}"
            )

    @override
    def call[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        classifier: ResultClassifier[ResultT] | None = None,
    ) -> ResultT:
        return self._invoke(stage, scope, operation, _ignore_result, classifier)

    @override
    def commit[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        committed: Callable[[ResultT], None],
    ) -> ResultT:
        return self._invoke(stage, scope, operation, committed, None)

    def _invoke[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        committed: Callable[[ResultT], None],
        classifier: ResultClassifier[ResultT] | None,
    ) -> ResultT:
        invocation = self._invocation(stage, scope)
        try:
            self._callbacks.publish(OperationStarted(invocation))
            result = operation()
            committed(result)
            completion = (
                Completion.SUCCESS
                if classifier is None
                else classifier.classify(result)
            )
        except BaseException as error:
            self._failed(invocation, error)
            raise
        self._callbacks.publish(OperationFinished(invocation, completion))
        return result

    @override
    def teardown[ResultT](
        self, stage: StageT, scope: OperationScope, operation: Callable[[], ResultT]
    ) -> ResultT:
        """Cleanup executes once even if its starting observer is interrupted."""
        invocation = self._invocation(stage, scope)
        before: BaseException | None = None
        try:
            self._callbacks.publish(OperationStarted(invocation))
        except BaseException as error:
            before = error
        try:
            result = operation()
        except BaseException as error:
            self._failed(invocation, error)
            if before is not None:
                BaseException.add_note(
                    before, f"Teardown also raised: {exception_text(error)}"
                )
                raise before from error
            raise
        try:
            self._callbacks.publish(OperationFinished(invocation, Completion.SUCCESS))
        except BaseException as error:
            if before is not None:
                raise before from error
            raise
        if before is not None:
            raise before
        return result
