"""The TUI scoreboard uses the shared immutable statistics model."""

from collections.abc import Hashable
from typing import override

from textual.widgets import Static

from game_cli.experience.base import StatisticsView
from game_cli.experience.models import MatchInformation
from game_cli.labels.base import ActionLabels
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.tui.base import TuiView
from game_cli.tui.shell.statistics_table import RichStatisticsView


class TuiStatisticsView[ActionT: Hashable](
    StatisticsView[ActionT, None],
    TuiView[SessionStatistics[ActionT] | StatisticsUnavailable, Static],
):
    def __init__(
        self, information: MatchInformation, labels: ActionLabels[ActionT]
    ) -> None:
        self._formatter = RichStatisticsView(information, labels)
        self._widget = Static("", id="statistics-view", markup=False)

    @property
    @override
    def widget(self) -> Static:
        return self._widget

    @override
    def present(
        self, model: SessionStatistics[ActionT] | StatisticsUnavailable, /
    ) -> None:
        self._widget.update(self._formatter.present(model))
