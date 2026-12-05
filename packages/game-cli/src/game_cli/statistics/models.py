"""Immutable session summaries are independent of CLI or widget presentation."""

from collections.abc import Hashable
from dataclasses import dataclass
from enum import Enum

from game_engine.domain.identities import DecisionId
from game_engine.domain.players import PlayerPair


class RoundOutcome(Enum):
    WIN = "win"
    LOSS = "loss"
    DRAW = "draw"


@dataclass(frozen=True, slots=True)
class Streak:
    outcome: RoundOutcome
    length: int


@dataclass(frozen=True, slots=True)
class ActionCount[ActionT: Hashable]:
    action: ActionT
    count: int


@dataclass(frozen=True, slots=True)
class PlayerStatistics[ActionT: Hashable]:
    wins: int
    losses: int
    draws: int
    score: float
    actions: tuple[ActionCount[ActionT], ...]
    current_streak: Streak | None
    longest_win_streak: int
    longest_loss_streak: int
    longest_draw_streak: int

    @property
    def win_rate(self) -> float:
        rounds = self.wins + self.losses + self.draws
        return self.wins / rounds if rounds else 0.0


@dataclass(frozen=True, slots=True)
class SessionStatistics[ActionT: Hashable]:
    completed_rounds: int
    players: PlayerPair[PlayerStatistics[ActionT]]
    last_decision: DecisionId | None


@dataclass(frozen=True, slots=True)
class StatisticsUnavailable:
    reason: str


type StatisticsModel[ActionT: Hashable] = (
    SessionStatistics[ActionT] | StatisticsUnavailable
)
