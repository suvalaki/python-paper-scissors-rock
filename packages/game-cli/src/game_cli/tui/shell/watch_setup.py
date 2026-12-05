"""Spectator setup chooses two policies and playback settings without human input."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label, Static

from game_cli.tui.pace_input import PaceInput
from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.opponent_source import OpponentSource
from game_cli.tui.shell.policy_picker import PolicyPicker
from game_cli.tui.shell.setup_fields import MatchSetupFields
from game_cli.tui.shell.watch_setup_values import WatchSetupValues
from game_engine.domain.identities import PlayerId


class WatchSetupScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("f5", "watch_pair", "Watch"),
        Binding("escape", "back", "Back"),
    ]

    def __init__(
        self,
        controller: ApplicationNavigator[ActionT, DefinitionT],
        identity: str | None = None,
    ) -> None:
        super().__init__()
        self.controller = controller
        entries = controller.service.library.entries
        first = entries[0].id if entries else None
        second = entries[min(1, len(entries) - 1)].id if entries else None
        if identity is not None:
            positions = controller.service.library.describe(identity).positions
            if positions == (PlayerId.FIRST,):
                first = identity
            else:
                second = identity
        self.first = PolicyPicker(entries, first, "first-policy")
        self.second = PolicyPicker(entries, second, "second-policy")
        self.opponent = OpponentSource(self.second)
        self.fields = MatchSetupFields("Watch until stopped")
        self.message = Static(
            "Choose two policies to watch compete.", id="setup-message", markup=False
        )

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield Label("Watch", classes="page-title")
            yield Label("First player policy")
            yield self.first
            yield Label("Second player")
            yield self.opponent
            yield self.fields
            yield Label("Seconds between rounds · log slider: 0.01 → 1 → 100")
            yield PaceInput(0.3, input_id="pace", id="setup-pace")
            yield self.message
        with Horizontal(classes="actions"):
            yield Button("Watch (F5)", id="watch-pair", variant="primary")
            yield Button("Back (Esc)", id="back")
        yield Footer()

    @on(Checkbox.Changed, "#use-dataset")
    def opponent_changed(self, event: Checkbox.Changed) -> None:
        self.fields.set_recorded(event.value)
        self.message.update(
            "Watch the first policy face recorded moves in order."
            if event.value
            else "Choose two policies to watch compete."
        )

    @on(Button.Pressed, "#watch-pair")
    def action_watch_pair(self) -> None:
        try:
            values = self.fields.values()
            watch = WatchSetupValues.model_validate(
                {
                    **values.model_dump(),
                    "pace_seconds": self.query_one("#pace", Input).value,
                }
            )
            recording = self.opponent.recording()
            if recording is None:
                match = self.controller.service.watch_match(
                    self.first.value,
                    self.second.value,
                    self.fields.duration(values),
                    watch.seed,
                )
            else:
                match = self.controller.service.recorded_match(
                    recording,
                    self.first.value,
                    self.fields.round_limit(values),
                    watch.seed,
                )
            self.controller.start_match(match, watch.pace_seconds)
        except (OSError, ValueError) as error:
            self.message.update(f"Cannot watch: {error}")

    @on(Button.Pressed, "#back")
    def action_back(self) -> None:
        self.controller.close_page()
