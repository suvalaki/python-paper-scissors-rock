"""Human play selects one opponent, independently of spectator configuration."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Footer, Header, Label, Static

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.opponent_source import OpponentSource
from game_cli.tui.shell.policy_picker import PolicyPicker
from game_cli.tui.shell.setup_fields import MatchSetupFields


class PlaySetupScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("f5", "play_selected", "Play"),
        Binding("f6", "random_opponent", "Random opponent"),
        Binding("escape", "back", "Back"),
    ]

    def __init__(
        self,
        controller: ApplicationNavigator[ActionT, DefinitionT],
        identity: str | None = None,
    ) -> None:
        super().__init__()
        self.controller, self.identity = controller, identity
        entries = controller.service.library.entries
        self.second = PolicyPicker(
            entries,
            identity,
            "second-policy",
        )
        self.opponent = OpponentSource(self.second)
        self.fields = MatchSetupFields("Play until exit")
        self.message = Static(
            "Choose the policy you want to play against.",
            id="setup-message",
            markup=False,
        )

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield Label("Play", classes="page-title")
            yield Label("Your opponent")
            yield self.opponent
            yield self.fields
            yield self.message
        with Horizontal(classes="actions"):
            yield Button("Play (F5)", id="play-selected", variant="primary")
            yield Button("Random (F6)", id="random-opponent")
            yield Button("Back (Esc)", id="back")
        yield Footer()

    @on(Checkbox.Changed, "#use-dataset")
    def opponent_changed(self, event: Checkbox.Changed) -> None:
        self.fields.set_recorded(event.value)
        self.query_one("#random-opponent", Button).disabled = event.value
        self.message.update(
            "Play against the recorded moves in order."
            if event.value
            else "Choose the policy you want to play against."
        )

    @on(Button.Pressed, "#play-selected")
    def action_play_selected(self) -> None:
        try:
            values = self.fields.values()
            recording = self.opponent.recording()
            if recording is None:
                match = self.controller.service.named_match(
                    self.second.value, self.fields.duration(values), values.seed
                )
            else:
                match = self.controller.service.recorded_match(
                    recording, None, self.fields.round_limit(values), values.seed
                )
            self.controller.start_match(match)
        except (OSError, ValueError) as error:
            self.message.update(f"Cannot start: {error}")

    @on(Button.Pressed, "#random-opponent")
    def action_random_opponent(self) -> None:
        if self.opponent.use_dataset.value:
            return
        try:
            values = self.fields.values()
            self.controller.start_match(
                self.controller.service.random_match(
                    (), self.fields.duration(values), values.seed
                )
            )
        except (OSError, ValueError) as error:
            self.message.update(f"Cannot start: {error}")

    @on(Button.Pressed, "#back")
    def action_back(self) -> None:
        self.controller.close_page()
