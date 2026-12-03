"""Execute operations and trusted commits independently of callback delivery."""

from collections.abc import Callable
from enum import Enum
from typing import override

from game_engine.contracts.middleware.base import (
    OperationMiddleware,
    ResultClassifier,
)
from game_engine.contracts.middleware.models import OperationScope


class NoopMiddleware[StageT: Enum](OperationMiddleware[StageT]):
    @override
    def call[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        classifier: ResultClassifier[ResultT] | None = None,
    ) -> ResultT:
        return operation()

    @override
    def commit[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        committed: Callable[[ResultT], None],
    ) -> ResultT:
        result = operation()
        committed(result)
        return result

    @override
    def teardown[ResultT](
        self, stage: StageT, scope: OperationScope, operation: Callable[[], ResultT]
    ) -> ResultT:
        return operation()
