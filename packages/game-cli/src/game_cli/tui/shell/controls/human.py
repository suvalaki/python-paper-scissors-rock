"""Buttons, shortcut keys and typed names share the same prompt ownership."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, override

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input

from game_cli.interaction.models import HumanAction
from game_cli.tui.input import PromptToken
from game_cli.tui.prompt_field import PromptField, PromptSubmitted
from game_cli.tui.shell.controls.action_button import ActionButton

if TYPE_CHECKING:
    from textual.widget import Widget


class HumanMatchControls[ActionT: Hashable](Vertical):
    def __init__(
        self, choice: PromptField, actions: tuple[HumanAction[ActionT], ...]
    ) -> None:
        super().__init__(id="game-controls")
        self.choice, self.actions = choice, actions
        choice.display = not actions
        self.buttons = tuple(
            ActionButton(action, choice, index)
            for index, action in enumerate(actions, 1)
        )
        self._keys = {
            key.casefold(): button
            for button in self.buttons
            for key in button.control.shortcuts
        }
        self._entry: Widget = self.buttons[0] if self.buttons else choice

    @property
    def widget(self) -> Vertical:
        return self

    @property
    def prompt_hint(self) -> str:
        if self.buttons:
            return (
                "Choose a move with the buttons or shortcut keys. Esc stops the match."
            )
        return "Type a listed choice, then press Enter. Esc stops the match."

    @override
    def compose(self) -> ComposeResult:
        with Horizontal(id="match-controls", classes="move-actions"):
            yield from self.buttons
            yield Button("Stop (Esc)", id="stop-match")
        yield self.choice
        # The compatibility ID remains available without spectator-only controls.
        panel = Horizontal(id="pace-controls")
        panel.display = False
        yield panel

    def on_mount(self) -> None:
        self.watch(self.choice, "disabled", self._availability)

    def _availability(self, disabled: bool) -> None:
        for button in self.buttons:
            button.disabled = disabled

    def request_prompt(self, token: PromptToken) -> bool:
        if not self.choice.activate(token):
            return False
        self._availability(False)
        self.screen.set_focus(self._entry)
        return True

    def on_prompt_submitted(self, message: PromptSubmitted) -> None:
        if message.field is self.choice and self.choice.owns_submission(message):
            self._entry = message.origin
            self._availability(True)

    def shortcut(self, key: str) -> bool:
        if isinstance(self.screen.focused, Input):
            return False
        button = self._keys.get(key.casefold())
        return button is not None and self.choice.submit_value(
            button.control.submission, origin=button
        )
