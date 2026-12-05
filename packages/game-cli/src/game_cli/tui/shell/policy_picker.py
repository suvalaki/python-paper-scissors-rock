"""A compact selected policy opens the shared descriptive selection dialog."""

from collections.abc import Hashable
from typing import ClassVar, override

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.widgets import Button

from game_cli.library.models import LibraryEntry
from game_cli.tui.shell.policy_picker_screen import PolicyPickerScreen


class PolicyPicker[ActionT: Hashable](Vertical):
    DEFAULT_CSS = """
    PolicyPicker { height: 3; }
    PolicyPicker Button { width: 1fr; text-align: left; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("down", "open", "Choose policy", show=False),
        Binding("space", "open", "Choose policy", show=False),
    ]

    def __init__(
        self,
        entries: tuple[LibraryEntry[ActionT], ...],
        value: str | None,
        identity: str,
    ) -> None:
        super().__init__(id=identity)
        if not entries:
            raise ValueError("a policy picker requires at least one policy")
        self.entries = entries
        self._by_id = {entry.id: entry for entry in entries}
        self._value = entries[0].id
        self._picker: PolicyPickerScreen[ActionT] | None = None
        self.value = value if value is not None else self._value

    @property
    def value(self) -> str:
        return self._value

    @value.setter
    def value(self, value: str) -> None:
        if value not in self._by_id:
            raise ValueError(f"unknown policy: {value}")
        self._value = value
        if self.is_mounted:
            self.query_one(Button).label = self._label()

    @property
    def expanded(self) -> bool:
        return self._picker is not None

    def _label(self) -> Text:
        return Text(f"{self._by_id[self.value].label}  ▾")

    @override
    def compose(self) -> ComposeResult:
        yield Button(self._label(), classes="policy-picker-button")

    @on(Button.Pressed)
    def action_open(self) -> None:
        if self._picker is None:
            self._picker = PolicyPickerScreen(self.entries, self.value)
            self.app.push_screen(self._picker, self._selected)

    def _selected(self, value: str | None) -> None:
        self._picker = None
        if value is not None:
            self.value = value
