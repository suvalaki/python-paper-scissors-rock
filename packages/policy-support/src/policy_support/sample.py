"""Completed, player-relative information retained by history strategies."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class Outcome(Enum):
    WIN = auto()
    DRAW = auto()
    LOSS = auto()

    @classmethod
    def from_reward(cls, reward: float) -> Outcome:
        if reward > 0:
            return cls.WIN
        return cls.LOSS if reward < 0 else cls.DRAW


@dataclass(frozen=True, slots=True)
class RoundSample[ActionT]:
    own: ActionT
    opponent: ActionT
    own_reward: float
    opponent_reward: float

    @property
    def joint(self) -> tuple[ActionT, ActionT]:
        return self.own, self.opponent
