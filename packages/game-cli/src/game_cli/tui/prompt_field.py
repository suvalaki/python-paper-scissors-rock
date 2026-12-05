"""Capture prompt ownership when the widget generates a submission."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from textual.message import Message
from textual.widgets import Input

if TYPE_CHECKING:
    from textual.widget import Widget

    from game_cli.tui.input import PromptToken


class PromptSubmitted(Message):
    def __init__(
        self,
        field: PromptField,
        token: PromptToken,
        value: str,
        origin: Widget | None = None,
    ) -> None:
        super().__init__()
        self.field, self.token, self.value = field, token, value
        self.origin = origin if origin is not None else field


class PromptField(Input):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Enter a listed name or number", id="choice", disabled=True
        )
        self.token: PromptToken | None = None
        self._last_sequence = 0
        self._submission: PromptSubmitted | None = None

    def request(self, token: PromptToken) -> None:
        if self.activate(token):
            self.focus()

    def activate(self, token: PromptToken) -> bool:
        if token.sequence <= self._last_sequence:
            return False
        self._last_sequence = token.sequence
        self.token = token
        self._submission = None
        self.disabled = False
        return True

    def owns_submission(self, message: PromptSubmitted) -> bool:
        return self._submission is message

    def submit_value(self, value: str, *, origin: Widget | None = None) -> bool:
        token = self.token
        if token is None or self.disabled:
            return False
        self.token = None
        self.disabled = True
        self.value = ""
        self._submission = PromptSubmitted(self, token, value, origin)
        self.post_message(self._submission)
        return True

    @override
    async def action_submit(self) -> None:
        self.submit_value(self.value)
