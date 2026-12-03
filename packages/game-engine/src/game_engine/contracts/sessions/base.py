"""Direct and instrumented sessions share a typed execution result."""

from abc import abstractmethod
from typing import Protocol

from game_engine.runtime.results import RunReport


class RunnableSession[RecordT](Protocol):
    @abstractmethod
    def run(self) -> RunReport[RecordT]: ...
