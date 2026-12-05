"""Outcome proportions and explicit empty/observed trend states."""

from collections.abc import Hashable
from dataclasses import dataclass
from math import isclose, isfinite

from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class OutcomeShares:
    first_win: float
    draw: float
    second_win: float

    def __post_init__(self) -> None:
        values = (self.first_win, self.draw, self.second_win)
        if any(
            isinstance(value, bool) or not isfinite(value) or not 0 <= value <= 1
            for value in values
        ):
            raise ValueError("outcome shares must be finite proportions in [0, 1]")
        if not isclose(sum(values), 1.0, rel_tol=0, abs_tol=1e-9):
            raise ValueError("outcome shares must sum to one")


@dataclass(frozen=True, slots=True)
class EmptyOutcomeTrend:
    span: int

    def __post_init__(self) -> None:
        require_count(self.span, minimum=1, name="outcome trend span")


@dataclass(frozen=True, slots=True)
class ObservedOutcomeTrend:
    span: int
    samples: int
    shares: OutcomeShares

    def __post_init__(self) -> None:
        require_count(self.span, minimum=1, name="outcome trend span")
        require_count(self.samples, minimum=1, name="outcome trend samples")


@dataclass(frozen=True, slots=True)
class UnavailableOutcomeTrend:
    span: int
    reason: str

    def __post_init__(self) -> None:
        require_count(self.span, minimum=1, name="outcome trend span")
        if not self.reason.strip():
            raise ValueError("an unavailable trend requires a reason")


type OutcomeTrend = EmptyOutcomeTrend | ObservedOutcomeTrend | UnavailableOutcomeTrend


@dataclass(frozen=True, slots=True)
class OutcomeBarModel[ActionT: Hashable]:
    statistics: SessionStatistics[ActionT] | StatisticsUnavailable
    trend: OutcomeTrend
