"""Recorded episodes inject input conversion and action-dependent outcome rules."""

from typing import Protocol

from game_pettingzoo.prediction.base import Observation


class ObservationProjector[InputT](Protocol):
    def encode(self, observation: InputT, /) -> Observation: ...


class OutcomeRule[TargetT](Protocol):
    @property
    def action_count(self) -> int: ...
    def target_index(self, target: TargetT) -> int: ...
    def reward(self, action: int, target: TargetT) -> float: ...
