"""A compact scoreboard compares both seats without prose paragraphs."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from rich.console import Group
from rich.table import Table
from rich.text import Text

from game_cli.experience.base import StatisticsView
from game_cli.experience.models import HumanIdentity, MatchInformation
from game_cli.experience.words import counted
from game_cli.labels.base import ActionLabels
from game_cli.statistics.models import (
    PlayerStatistics,
    SessionStatistics,
    StatisticsUnavailable,
    Streak,
)


def _streak(streak: Streak | None) -> str:
    return "—" if streak is None else f"{streak.outcome.value} x{streak.length}"


@dataclass(frozen=True, slots=True)
class RichStatisticsView[ActionT: Hashable](StatisticsView[ActionT, Group]):
    information: MatchInformation
    labels: ActionLabels[ActionT]

    @override
    def present(
        self, model: SessionStatistics[ActionT] | StatisticsUnavailable, /
    ) -> Group:
        if isinstance(model, StatisticsUnavailable):
            return Group(
                Text(f"Statistics unavailable: {model.reason}", style="yellow")
            )
        first, second = model.players.first, model.players.second
        headings = (
            ("You", "Them")
            if isinstance(self.information.participants.first, HumanIdentity)
            else ("P1", "P2")
        )
        table = Table(
            box=None,
            expand=True,
            padding=(0, 1),
            collapse_padding=True,
            header_style="bold",
        )
        table.add_column("", ratio=2)
        table.add_column(headings[0], justify="right", ratio=1)
        table.add_column(headings[1], justify="right", ratio=1)
        self._totals(table, first, second)
        table.add_row("Moves", "", "", style="bold dim", end_section=True)
        for left, right in zip(first.actions, second.actions, strict=True):
            table.add_row(
                Text(self.labels.label(left.action)), str(left.count), str(right.count)
            )
        table.add_row(
            "Streak", _streak(first.current_streak), _streak(second.current_streak)
        )
        table.add_row(
            "Best wins", str(first.longest_win_streak), str(second.longest_win_streak)
        )
        table.add_row(
            "Best losses",
            str(first.longest_loss_streak),
            str(second.longest_loss_streak),
        )
        table.add_row(
            "Best draws",
            str(first.longest_draw_streak),
            str(second.longest_draw_streak),
        )
        return Group(
            Text(counted(model.completed_rounds, "round"), style="bold"),
            table,
            Text("Win rate includes draws", style="dim"),
        )

    @staticmethod
    def _totals(
        table: Table,
        first: PlayerStatistics[ActionT],
        second: PlayerStatistics[ActionT],
    ) -> None:
        table.add_row(
            "Score", f"{first.score:g}", f"{second.score:g}", style="bold #67e8f9"
        )
        table.add_row("Wins", str(first.wins), str(second.wins), style="#4ade80")
        table.add_row("Losses", str(first.losses), str(second.losses), style="#fb7185")
        table.add_row("Draws", str(first.draws), str(second.draws), style="#facc15")
        table.add_row("Win rate", f"{first.win_rate:.1%}", f"{second.win_rate:.1%}")
