"""A policy selection dialog wraps descriptions beside stable names and IDs."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label, OptionList
from textual.widgets.option_list import Option

from game_cli.library.models import LibraryEntry
from game_cli.tui.shell.policy_option import policy_option


class PolicyPickerScreen[ActionT: Hashable](ModalScreen[str | None]):
    DEFAULT_CSS = """
    PolicyPickerScreen { align: center middle; background: $background 70%; }
    PolicyPickerScreen > Vertical {
        width: 95%; height: 85%; border: round $accent; padding: 0 1;
    }
    PolicyPickerScreen OptionList { height: 1fr; border: none; }
    PolicyPickerScreen Label { height: auto; text-style: bold; }
    PolicyPickerScreen Button { height: 3; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [Binding("escape", "cancel", "Cancel")]

    def __init__(
        self, entries: tuple[LibraryEntry[ActionT], ...], selected: str
    ) -> None:
        super().__init__()
        self.entries, self.selected = entries, selected

    @override
    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label("Choose a policy · name / description")
            yield OptionList(
                *(Option(policy_option(entry), id=entry.id) for entry in self.entries),
                id="policy-options",
            )
            yield Label("↑/↓ select · Enter confirms · Esc cancels")
            yield Button("Cancel (Esc)", id="cancel-policy")

    def on_mount(self) -> None:
        options = self.query_one(OptionList)
        options.highlighted = next(
            index
            for index, entry in enumerate(self.entries)
            if entry.id == self.selected
        )
        options.focus()

    @on(OptionList.OptionSelected)
    def choose(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.dismiss(event.option.id)

    @on(Button.Pressed, "#cancel-policy")
    def action_cancel(self) -> None:
        self.dismiss(None)
