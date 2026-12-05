"""A keyboard-accessible home view introduces the available application actions."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.welcome_view import TuiWelcomeView


class HomeScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    DEFAULT_CSS = """
    HomeScreen .home-section { height: auto; }
    HomeScreen .section-title { height: 1; text-style: bold; color: $accent; }
    HomeScreen .home-section .actions { height: 3; margin: 0 0 1 0; }
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("g", "quick_play", "Quick Play"),
        Binding("p", "play", "Play"),
        Binding("w", "watch", "Watch"),
        Binding("l", "policies", "Policies", show=False),
        Binding("n", "new_policy", "New policy", show=False),
        Binding("i", "import_policy", "Import", show=False),
        Binding("h", "instructions", "How to Play", show=False),
        Binding("b", "reports", "Reports", show=False),
        Binding("q", "close", "Exit"),
    ]

    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.view = TuiWelcomeView()

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield self.view.widget
            with Vertical(classes="home-section"):
                yield Label("Game", classes="section-title")
                with Horizontal(classes="actions"):
                    yield Button("Quick Play (G)", id="quick-play", variant="primary")
                    yield Button("Play (P)", id="play")
                    yield Button("Watch (W)", id="watch")
            with Vertical(classes="home-section"):
                yield Label("Policy setup", classes="section-title")
                with Horizontal(classes="actions"):
                    yield Button("Policies (L)", id="policies")
                    yield Button("New policy (N)", id="new-policy")
                    yield Button("Import (I)", id="import-policy")
            with Vertical(classes="home-section"):
                yield Label("Help & reports", classes="section-title")
                with Horizontal(classes="actions"):
                    yield Button("How to Play (H)", id="how-to-play")
                    yield Button("Reports (B)", id="reports")
                    yield Button("Exit (Q)", id="exit-app")
            yield Static(
                "Choose an action. Tab moves focus; Enter activates a button.",
                markup=False,
            )
        yield Footer()

    def on_mount(self) -> None:
        self.view.present(self.controller.service.welcome_model)

    @on(Button.Pressed, "#quick-play")
    def action_quick_play(self) -> None:
        self.controller.quick_play()

    @on(Button.Pressed, "#play")
    def action_play(self) -> None:
        self.controller.open_play_setup()

    @on(Button.Pressed, "#watch")
    def action_watch(self) -> None:
        self.controller.open_watch_setup()

    @on(Button.Pressed, "#policies")
    def action_policies(self) -> None:
        self.controller.open_library()

    @on(Button.Pressed, "#new-policy")
    def action_new_policy(self) -> None:
        self.controller.open_create_policy()

    @on(Button.Pressed, "#import-policy")
    def action_import_policy(self) -> None:
        self.controller.open_import()

    @on(Button.Pressed, "#how-to-play")
    def action_instructions(self) -> None:
        self.controller.open_instructions()

    @on(Button.Pressed, "#reports")
    def action_reports(self) -> None:
        self.controller.open_reports()

    @on(Button.Pressed, "#exit-app")
    def action_close(self) -> None:
        self.controller.exit_application()
