"""Dropdown rows place a literal policy name beside its wrapped explanation."""

from collections.abc import Hashable

from rich.table import Table
from rich.text import Text

from game_cli.library.models import LibraryEntry


def policy_option[ActionT: Hashable](entry: LibraryEntry[ActionT]) -> Table:
    row = Table.grid(expand=True, padding=(0, 1))
    row.add_column(ratio=1, min_width=12, max_width=24)
    row.add_column(ratio=3)
    name = Text(entry.label, style="bold", overflow="fold", no_wrap=False)
    name.append(f"\n{entry.id}", style="dim")
    row.add_row(name, Text(entry.description, overflow="fold", no_wrap=False))
    return row
