"""A typed table view presents the same library entries as the CLI formatter."""

from collections.abc import Hashable
from typing import override

from textual.widgets import DataTable

from game_cli.experience.base import PolicyLibraryView
from game_cli.library.models import LibraryEntry
from game_cli.tui.base import TuiView


class TuiPolicyLibraryView[ActionT: Hashable](
    PolicyLibraryView[ActionT, None],
    TuiView[tuple[LibraryEntry[ActionT], ...], DataTable[str]],
):
    def __init__(self) -> None:
        self._widget = DataTable[str](id="policy-table", cursor_type="row")

    @property
    @override
    def widget(self) -> DataTable[str]:
        return self._widget

    @override
    def present(self, model: tuple[LibraryEntry[ActionT], ...], /) -> None:
        if not self._widget.columns:
            self._widget.add_columns("ID", "Policy", "Type", "Availability")
        self._widget.clear()
        for entry in model:
            self._widget.add_row(
                entry.id,
                entry.label,
                entry.kind,
                entry.availability.status,
                key=entry.id,
            )
