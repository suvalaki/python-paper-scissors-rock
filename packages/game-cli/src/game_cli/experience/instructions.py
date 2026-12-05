"""Game-owned rules and application controls have a shared text view."""

from typing import override

from game_cli.experience.base import InstructionsView
from game_cli.experience.models import Instructions


class PlainInstructionsView(InstructionsView[str]):
    @override
    def present(self, model: Instructions, /) -> str:
        return "\n".join((model.title, *model.rules, "", *model.controls)) + "\n"
