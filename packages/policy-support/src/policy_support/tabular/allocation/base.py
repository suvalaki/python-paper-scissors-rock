"""A terminal allocation declares its additional row and nominal identity."""

from abc import abstractmethod
from typing import Protocol

from policy_support.tabular.identities import StateId


class TerminalAllocation(Protocol):
    @property
    @abstractmethod
    def rows(self) -> int: ...

    @abstractmethod
    def state(self, context_states: int, /) -> StateId | None: ...
