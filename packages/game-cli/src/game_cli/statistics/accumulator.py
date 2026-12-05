"""Bounded per-seat counters build immutable public statistics snapshots."""

from collections.abc import Hashable

from game_cli.statistics.models import (
    ActionCount,
    PlayerStatistics,
    RoundOutcome,
    Streak,
)
from game_engine.domain.choices import ChoiceCatalogue


class PlayerAccumulator[ActionT: Hashable]:
    def __init__(self, catalogue: ChoiceCatalogue[ActionT]) -> None:
        self.actions = dict.fromkeys(catalogue.actions, 0)
        self.outcomes = dict.fromkeys(RoundOutcome, 0)
        self.longest = dict.fromkeys(RoundOutcome, 0)
        self.current: Streak | None = None

    def accept(self, action: ActionT, outcome: RoundOutcome) -> None:
        self.actions[action] += 1
        self.outcomes[outcome] += 1
        length = (
            self.current.length + 1
            if self.current is not None and self.current.outcome is outcome
            else 1
        )
        self.current = Streak(outcome, length)
        self.longest[outcome] = max(self.longest[outcome], length)

    def snapshot(self, score: float) -> PlayerStatistics[ActionT]:
        return PlayerStatistics(
            self.outcomes[RoundOutcome.WIN],
            self.outcomes[RoundOutcome.LOSS],
            self.outcomes[RoundOutcome.DRAW],
            score,
            tuple(ActionCount(action, count) for action, count in self.actions.items()),
            self.current,
            self.longest[RoundOutcome.WIN],
            self.longest[RoundOutcome.LOSS],
            self.longest[RoundOutcome.DRAW],
        )
