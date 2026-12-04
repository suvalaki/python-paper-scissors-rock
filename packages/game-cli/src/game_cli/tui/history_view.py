"""The screen history view receives only bounded, confirmed rounds."""

from collections.abc import Hashable

from game_cli.game import Record
from game_cli.labels.base import ActionLabels
from game_cli.tui.text_view import TextualView
from game_cli.views.history import PlainHistoryView


class TuiHistoryView[ActionT: Hashable](TextualView[tuple[Record[ActionT], ...]]):
    def __init__(self, labels: ActionLabels[ActionT]) -> None:
        super().__init__(PlainHistoryView(labels), "History", "history-view")
