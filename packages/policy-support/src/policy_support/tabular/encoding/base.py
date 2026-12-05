"""Generic encoding contracts keep input, state and rolling-move types related."""

from abc import abstractmethod
from typing import Protocol


class StateEncoder[InputT, StateT](Protocol):
    @property
    @abstractmethod
    def state_count(self) -> int: ...

    @abstractmethod
    def encode(self, observation: InputT, /) -> StateT: ...

    @abstractmethod
    def decode(self, state: StateT, /) -> InputT: ...


class RollingStateEncoder[InputT, StateT, MoveT](
    StateEncoder[InputT, StateT], Protocol
):
    @property
    @abstractmethod
    def initial(self) -> StateT: ...

    @abstractmethod
    def advance(self, state: StateT, move: MoveT, /) -> StateT: ...
