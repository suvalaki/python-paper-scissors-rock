"""Spectator controls expose playback without human move entry."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, override

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Label

from game_cli.tui.input import PromptToken
from game_cli.tui.pace_input import PaceInput
from game_cli.tui.prompt_field import PromptField

if TYPE_CHECKING:
    from game_cli.interaction.models import HumanAction


class SpectatorMatchControls[ActionT: Hashable](Vertical):
    def __init__(self, choice: PromptField, pace: float) -> None:
        super().__init__(id="game-controls")
        self.choice = choice
        self.actions: tuple[HumanAction[ActionT], ...] = ()
        self.pace = pace
        choice.display = False

    @property
    def widget(self) -> Vertical:
        return self

    @property
    def prompt_hint(self) -> str:
        return "Use the playback controls to pause, resume or stop."

    @override
    def compose(self) -> ComposeResult:
        yield self.choice
        with Horizontal(classes="actions", id="match-controls"):
            yield Button("Pause", id="pause")
            yield Button("Resume", id="resume")
            yield Button("Step (N)", id="step")
            yield Button("Stop (Esc)", id="stop-match")
        with Horizontal(classes="fields", id="pace-controls"):
            yield Label("Pace (s)", classes="pace-label")
            yield PaceInput(self.pace, input_id="match-pace", id="live-pace")
            yield Button("Set pace", id="set-pace")

    def request_prompt(self, token: PromptToken) -> bool:
        return False

    def shortcut(self, key: str) -> bool:
        return False
