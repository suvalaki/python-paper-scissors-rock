"""A match panel owns prompt entry and its role-specific controls."""

from collections.abc import Hashable
from typing import Protocol

from textual.containers import Vertical

from game_cli.interaction.models import HumanAction
from game_cli.tui.input import PromptToken
from game_cli.tui.prompt_field import PromptField


class MatchControls[ActionT: Hashable](Protocol):
    choice: PromptField
    actions: tuple[HumanAction[ActionT], ...]

    @property
    def widget(self) -> Vertical: ...

    @property
    def prompt_hint(self) -> str: ...

    def request_prompt(self, token: PromptToken) -> bool: ...

    def shortcut(self, key: str) -> bool: ...
