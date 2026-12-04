"""Capture prompt ownership when the widget generates a submission."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from textual.message import Message
from textual.widgets import Input

if TYPE_CHECKING:
    from game_cli.tui.input import PromptToken


class PromptSubmitted(Message):
    def __init__(self, field: PromptField, token: PromptToken, value: str) -> None:
        super().__init__()
        self.field, self.token, self.value = field, token, value


class PromptField(Input):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Enter a listed name or number", id="choice", disabled=True
        )
        self.token: PromptToken | None = None

    def request(self, token: PromptToken) -> None:
        self.token = token
        self.disabled = False
        self.focus()

    @override
    async def action_submit(self) -> None:
        token = self.token
        if token is None or self.disabled:
            return
        self.token = None
        self.disabled = True
        value, self.value = self.value, ""
        self.post_message(PromptSubmitted(self, token, value))
