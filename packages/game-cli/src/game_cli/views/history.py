"""Text history formatting consumes confirmed engine records only."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.game import Record
from game_cli.labels.base import ActionLabels
from game_cli.views.base import HistoryView


@dataclass(frozen=True, slots=True)
class PlainHistoryView[ActionT: Hashable](HistoryView[ActionT, str]):
    labels: ActionLabels[ActionT]

    @override
    def present(self, model: tuple[Record[ActionT], ...], /) -> str:
        return "".join(self.round_text(record) for record in model)

    def round_text(self, record: Record[ActionT]) -> str:
        reward = record.players.first.reward.value
        result = "win" if reward > 0 else "loss" if reward < 0 else "tie"
        first = self.labels.label(record.players.first.action)
        second = self.labels.label(record.players.second.action)
        return (
            f"Round {record.decision.round_number}: "
            f"you={first}, computer={second} -> {result}\n"
        )
