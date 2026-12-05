"""A text catalogue uses shared descriptions without loading live policies."""

from collections.abc import Hashable
from textwrap import wrap
from typing import override

from game_cli.experience.base import PolicyLibraryView
from game_cli.library.models import LibraryEntry


class PlainPolicyLibraryView[ActionT: Hashable](PolicyLibraryView[ActionT, str]):
    @override
    def present(self, model: tuple[LibraryEntry[ActionT], ...], /) -> str:
        lines = ["Policy library"]
        for entry in model:
            lines.append(
                f"{entry.id}: {entry.label} ({entry.kind}; {entry.availability.status})"
            )
            lines.extend("  " + line for line in wrap(entry.description, width=76))
        return "\n".join(lines) + "\n"
