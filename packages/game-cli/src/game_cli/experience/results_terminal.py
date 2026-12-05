"""Collect every committed round and print only the final match statistics."""

from collections.abc import Hashable
from typing import override

from game_cli.experience.models import SessionSummary
from game_cli.experience.outcome_heading import outcome_heading
from game_cli.experience.statistics import PlainStatisticsView
from game_cli.experience.terminal import ExperiencePresentation
from game_cli.game import Event
from game_engine.domain.transitions import Transition


class ResultsPresentation[ActionT: Hashable](ExperiencePresentation[ActionT]):
    @override
    def render(self, event: Event[ActionT], /) -> None:
        if isinstance(event, Transition):
            self.state.accept(event)
            return
        summary = self.state.finish(event)
        self._write(self.format_summary(summary))

    def format_summary(self, summary: SessionSummary[ActionT]) -> str:
        statistics = PlainStatisticsView(summary.information, self.labels)
        return f"{outcome_heading(summary.outcome)}\n{statistics.present(summary.statistics)}"
