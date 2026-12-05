"""Named per-seat statistics have no hardcoded human/computer assumptions."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.experience.base import StatisticsView
from game_cli.experience.models import MatchInformation
from game_cli.experience.words import counted
from game_cli.labels.base import ActionLabels
from game_cli.statistics.models import (
    PlayerStatistics,
    SessionStatistics,
    StatisticsUnavailable,
)


@dataclass(frozen=True, slots=True)
class PlainStatisticsView[ActionT: Hashable](StatisticsView[ActionT, str]):
    information: MatchInformation
    labels: ActionLabels[ActionT]

    def _player(self, name: str, statistics: PlayerStatistics[ActionT]) -> str:
        actions = ", ".join(
            f"{self.labels.label(item.action)}={item.count}"
            for item in statistics.actions
        )
        streak = statistics.current_streak
        current = (
            f"{streak.outcome.value} x{streak.length}" if streak is not None else "none"
        )
        return (
            f"{name}: {counted(statistics.wins, 'win')}, "
            f"{counted(statistics.losses, 'loss', 'losses')}, "
            f"{counted(statistics.draws, 'draw')}; win rate {statistics.win_rate:.1%}; "
            f"score {statistics.score:g}\n"
            f"  Actions: {actions}. Current streak: {current}. "
            f"Longest win/loss/draw: {statistics.longest_win_streak}/"
            f"{statistics.longest_loss_streak}/{statistics.longest_draw_streak}\n"
        )

    @override
    def present(
        self, model: SessionStatistics[ActionT] | StatisticsUnavailable, /
    ) -> str:
        if isinstance(model, StatisticsUnavailable):
            return f"Statistics unavailable: {model.reason}\n"
        return (
            f"Statistics: {counted(model.completed_rounds, 'completed round')} "
            "(win rate includes draws)\n"
            + self._player(
                self.information.participants.first.label, model.players.first
            )
            + self._player(
                self.information.participants.second.label, model.players.second
            )
        )
