"""A final Watch report with display labels and machine-readable outcomes."""

from collections.abc import Hashable
from typing import override

from pydantic import BaseModel

from game_cli.experience.models import MatchInformation, SessionSummary
from game_cli.experience.outcome_heading import outcome_heading
from game_cli.experience.results_terminal import ResultsPresentation
from game_cli.report_output import json_output
from game_cli.statistics.models import (
    ActionCount,
    PlayerStatistics,
    StatisticsUnavailable,
)
from game_engine.domain.players import PlayerPair


class WatchReport(BaseModel):
    match: MatchInformation
    completed_rounds: int
    outcome: str
    statistics: PlayerPair[PlayerStatistics[str]] | StatisticsUnavailable


class JsonResultsPresentation[ActionT: Hashable](ResultsPresentation[ActionT]):
    def _labelled(self, player: PlayerStatistics[ActionT]) -> PlayerStatistics[str]:
        return PlayerStatistics(
            player.wins,
            player.losses,
            player.draws,
            player.score,
            tuple(
                ActionCount(self.labels.label(a.action), a.count)
                for a in player.actions
            ),
            player.current_streak,
            player.longest_win_streak,
            player.longest_loss_streak,
            player.longest_draw_streak,
        )

    @override
    def format_summary(self, summary: SessionSummary[ActionT]) -> str:
        stats = summary.statistics
        return json_output(
            WatchReport(
                match=summary.information,
                completed_rounds=summary.outcome.progress.completed_rounds,
                outcome=outcome_heading(summary.outcome),
                statistics=stats
                if isinstance(stats, StatisticsUnavailable)
                else PlayerPair(
                    self._labelled(stats.players.first),
                    self._labelled(stats.players.second),
                ),
            )
        )
