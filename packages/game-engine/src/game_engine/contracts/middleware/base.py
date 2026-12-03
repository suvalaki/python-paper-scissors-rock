"""Operation bracketing preserves the result type and explicit commit boundary."""

from abc import abstractmethod
from collections.abc import Callable
from enum import Enum
from typing import Protocol

from game_engine.contracts.middleware.models import Completion, OperationScope


class ResultClassifier[ResultT](Protocol):
    @abstractmethod
    def classify(self, result: ResultT, /) -> Completion: ...


class OperationMiddleware[StageT: Enum](Protocol):
    @abstractmethod
    def call[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        classifier: ResultClassifier[ResultT] | None = None,
    ) -> ResultT: ...

    @abstractmethod
    def commit[ResultT](
        self,
        stage: StageT,
        scope: OperationScope,
        operation: Callable[[], ResultT],
        committed: Callable[[ResultT], None],
    ) -> ResultT: ...

    @abstractmethod
    def teardown[ResultT](
        self, stage: StageT, scope: OperationScope, operation: Callable[[], ResultT]
    ) -> ResultT: ...
