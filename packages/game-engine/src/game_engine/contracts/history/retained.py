"""A retained session history declares its available extent independently."""

from abc import abstractmethod
from typing import Protocol

from game_engine.contracts.history.base import SessionHistory
from game_engine.history.window import RetainedWindow


class RetainedSessionHistory[RecordT](SessionHistory[RecordT], Protocol):
    @abstractmethod
    def window(self) -> RetainedWindow[RecordT]: ...
