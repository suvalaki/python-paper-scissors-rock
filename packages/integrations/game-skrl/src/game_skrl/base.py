"""Explicit contracts at the untrusted framework and typed collection boundaries."""

from typing import Protocol

from torch import Tensor

from game_engine.domain.players import PlayerPair
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample


class StockParallel(Protocol):
    def reset(self) -> tuple[object, object]: ...

    def step(
        self, actions: dict[str, Tensor]
    ) -> tuple[object, object, object, object, object]: ...

    def state(self) -> object: ...

    def close(self) -> None: ...


class TensorCollection[ActionT](Protocol):
    def reset(self, seed: int | None = None) -> PlayerPair[StateId]: ...

    def step(
        self, actions: PlayerPair[Tensor]
    ) -> PlayerPair[LearningSample[StateId, ActionT]]: ...

    def state(self) -> Tensor: ...

    def close(self) -> None: ...
