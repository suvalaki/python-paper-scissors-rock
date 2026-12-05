"""Capture a move in the current prompt before queuing its submission message."""

from collections.abc import Hashable
from typing import ClassVar, Self, override

from rich.text import Text
from textual.binding import Binding, BindingType
from textual.widgets import Button

from game_cli.interaction.models import HumanAction
from game_cli.tui.prompt_field import PromptField


class ActionButton[ActionT: Hashable](Button):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("space", "press", "Choose move", show=False),
    ]

    def __init__(
        self, action: HumanAction[ActionT], field: PromptField, number: int
    ) -> None:
        keys = "/".join(key.upper() for key in action.shortcuts)
        super().__init__(
            Text(f"{action.label} ({keys})" if keys else action.label),
            id=f"move-{number}",
            disabled=True,
        )
        self.control, self.field = action, field

    @override
    def press(self) -> Self:
        if not self.disabled and self.display:
            self.field.submit_value(self.control.submission, origin=self)
        return self
