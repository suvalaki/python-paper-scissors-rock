"""A bounded table aligns committed moves and follows each new round."""

from collections.abc import Hashable
from typing import override

from rich.cells import cell_len
from rich.text import Text
from textual.widgets import DataTable

from game_cli.experience.models import HumanIdentity, MatchInformation
from game_cli.game import Record
from game_cli.labels.base import ActionLabels
from game_cli.statistics.models import RoundOutcome
from game_cli.statistics.reward_sign import RewardSignClassifier
from game_cli.tui.base import TuiView
from game_cli.views.base import HistoryView
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId


class TuiMatchHistoryView[ActionT: Hashable](
    HistoryView[ActionT, None],
    TuiView[tuple[Record[ActionT], ...], DataTable[Text]],
):
    def __init__(
        self,
        information: MatchInformation,
        labels: ActionLabels[ActionT],
        catalogue: ChoiceCatalogue[ActionT],
    ) -> None:
        self.labels = labels
        self.human = isinstance(information.participants.first, HumanIdentity)
        self._action_width = max(
            cell_len(labels.label(action)) for action in catalogue.actions
        )
        self._round_width = 6
        self._widget = DataTable[Text](
            id="match-history",
            cursor_type="none",
            zebra_stripes=True,
            show_row_labels=False,
            show_cursor=False,
            cell_padding=0,
        )

    @property
    @override
    def widget(self) -> DataTable[Text]:
        return self._widget

    @override
    def present(self, model: tuple[Record[ActionT], ...], /) -> None:
        table = self._widget
        width = max(6, len(str(model[-1].decision.round_number)) + 1) if model else 6
        if width > self._round_width:
            self._round_width = width
            table.clear(columns=True)
        if not table.columns:
            first, second = ("You", "Them") if self.human else ("P1", "P2")
            table.add_column("Round", width=self._round_width)
            table.add_column(f" {first}", width=max(self._action_width, len(first)) + 1)
            table.add_column(
                f" {second}", width=max(self._action_width, len(second)) + 1
            )
            table.add_column(" Result", width=7)
        table.clear()
        for record in model:
            table.add_row(
                Text(str(record.decision.round_number), justify="right"),
                Text(f" {self.labels.label(record.players.first.action)}"),
                Text(f" {self.labels.label(record.players.second.action)}"),
                self._result(record),
                key=str(record.decision.round_number),
            )
        if model:
            table.call_after_refresh(self._follow_latest)

    def _follow_latest(self) -> None:
        if self._widget.is_mounted:
            self._widget.scroll_end(animate=False, immediate=True, x_axis=False)

    def _result(self, record: Record[ActionT]) -> Text:
        outcome = RewardSignClassifier[ActionT]().classify(record, PlayerId.FIRST)
        captions = (
            {
                RoundOutcome.WIN: "Win",
                RoundOutcome.LOSS: "Loss",
                RoundOutcome.DRAW: "Draw",
            }
            if self.human
            else {
                RoundOutcome.WIN: "P1 win",
                RoundOutcome.LOSS: "P2 win",
                RoundOutcome.DRAW: "Draw",
            }
        )
        colors = {
            RoundOutcome.WIN: "#4ade80",
            RoundOutcome.LOSS: "#fb7185",
            RoundOutcome.DRAW: "#facc15",
        }
        return Text(f" {captions[outcome]}", style=colors[outcome])
