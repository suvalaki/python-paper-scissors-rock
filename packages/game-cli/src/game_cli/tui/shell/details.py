"""Inspect a recipe or saved table through the shared description service."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Static

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.details_view import TuiPolicyDetailsView


class PolicyDetailsScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("p", "play", "Play"),
        Binding("w", "watch", "Watch"),
        Binding("escape", "back", "Back"),
    ]

    def __init__(
        self, controller: ApplicationNavigator[ActionT, DefinitionT], identity: str
    ) -> None:
        super().__init__()
        self.controller, self.identity = controller, identity
        self.view = TuiPolicyDetailsView[ActionT]()
        self.message = Static("", markup=False)

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield self.view.widget
            yield self.message
        with Horizontal(classes="actions"):
            yield Button("Play (P)", id="play-policy")
            yield Button("Watch (W)", id="watch-policy")
            yield Button("Back (Esc)", id="back")
        yield Footer()

    def on_mount(self) -> None:
        try:
            self.view.present(self.controller.service.library.describe(self.identity))
        except (OSError, ValueError) as error:
            self.message.update(f"Cannot inspect: {error}")

    @on(Button.Pressed, "#play-policy")
    def action_play(self) -> None:
        self.controller.open_play_setup(self.identity)

    @on(Button.Pressed, "#watch-policy")
    def action_watch(self) -> None:
        self.controller.open_watch_setup(self.identity)

    @on(Button.Pressed, "#back")
    def action_back(self) -> None:
        self.controller.close_page()
