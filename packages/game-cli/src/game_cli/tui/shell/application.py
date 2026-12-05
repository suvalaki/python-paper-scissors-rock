"""A navigable shell composes shared application services and focused screens."""

from collections.abc import Hashable
from typing import ClassVar, override

from textual.app import App
from textual.binding import Binding, BindingType

from game_cli.experience.match import PreparedMatch
from game_cli.tui.shell.base import ApplicationService
from game_cli.tui.shell.create_policy import CreatePolicyScreen
from game_cli.tui.shell.details import PolicyDetailsScreen
from game_cli.tui.shell.home import HomeScreen
from game_cli.tui.shell.import_screen import ImportScreen
from game_cli.tui.shell.instructions import InstructionsScreen
from game_cli.tui.shell.library import LibraryScreen
from game_cli.tui.shell.match_screen import MatchScreen
from game_cli.tui.shell.reports import ReportScreen
from game_cli.tui.shell.setup import SetupScreen
from game_cli.tui.shell.watch_setup import WatchSetupScreen


class PolicyApplication[ActionT: Hashable, DefinitionT](App[int]):
    CSS = """
    Screen { padding: 0 1; }
    .actions, .fields { height: auto; margin: 1 0; }
    .actions Button { margin-right: 1; min-width: 12; }
    .fields Input { width: 1fr; margin-right: 1; }
    #welcome-view, #instructions-view, #policy-details {
        border: round $accent; height: auto; padding: 1;
    }
    #game-view, #match-information { height: auto; padding: 0 1; }
    #match-body { height: 1fr; }
    #history-panel, #statistics-panel { border: round $secondary; }
    #history-panel { width: 3fr; }
    #statistics-panel { width: 2fr; }
    #match-history { height: 1fr; }
    #statistics-view { height: auto; padding: 0 1; }
    #outcome-bars { height: auto; margin-top: 1; padding: 0 1; }
    #match-summary { height: auto; }
    #match-message, #library-message, #import-message { height: auto; color: $warning; }
    #summary-panel { height: auto; max-height: 3; }
    #policy-table { height: 1fr; }
    #create-explanation, #create-preview, #create-message, .parameter-help { height: auto; }
    #create-explanation { border: round $accent; padding: 1; }
    #create-notes { height: 4; }
    #policy-parameters, PolicyParameterForm { height: auto; }
    .parameter-help { color: $text-muted; margin-bottom: 1; }
    CreationFeedback { border: solid transparent; }
    CreationFeedback:focus { border: solid $accent; }
    #library-description { height: auto; max-height: 6; overflow-y: auto; }
    .setup-fields, #game-controls { height: auto; }
    .page-title { height: auto; text-style: bold; margin-bottom: 1; }
    .move-actions { height: 3; }
    .move-actions Button { width: 1fr; min-width: 8; margin-right: 1; }
    #game-controls .actions, #game-controls .fields { height: 3; margin: 0; }
    #pace-controls { align: left middle; }
    #pace-controls .pace-label { width: auto; margin-right: 1; }
    HomeScreen #welcome-view { padding: 0 1; }
    HomeScreen .home-section .actions { height: 3; margin: 0 0 1 0; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+c", "interrupt", "Exit", priority=True),
    ]

    def __init__(
        self,
        service: ApplicationService[ActionT, DefinitionT],
        initial: PreparedMatch[ActionT] | None = None,
        pace: float = 0.0,
        title: str = "Policy library",
    ) -> None:
        super().__init__()
        self._service = service
        self.initial, self.initial_pace = initial, pace
        self.title = title

    @property
    def service(self) -> ApplicationService[ActionT, DefinitionT]:
        return self._service

    def on_mount(self) -> None:
        self.push_screen(HomeScreen(self))
        if self.initial is not None:
            self.start_match(self.initial, self.initial_pace)

    def open_library(self) -> None:
        self.push_screen(LibraryScreen(self))

    def open_details(self, identity: str) -> None:
        self.push_screen(PolicyDetailsScreen(self, identity))

    def open_setup(self, identity: str | None = None) -> None:
        self.open_play_setup(identity)

    def open_play_setup(self, identity: str | None = None) -> None:
        self.push_screen(SetupScreen(self, identity))

    def open_watch_setup(self, identity: str | None = None) -> None:
        self.push_screen(WatchSetupScreen(self, identity))

    def open_import(self) -> None:
        self.push_screen(ImportScreen(self))

    def open_create_policy(self) -> None:
        self.push_screen(CreatePolicyScreen(self))

    def open_instructions(self) -> None:
        self.push_screen(InstructionsScreen(self))

    def open_reports(self) -> None:
        self.push_screen(ReportScreen(self))

    def close_page(self) -> None:
        if not isinstance(self.screen, MatchScreen):
            self.pop_screen()

    def quick_play(self) -> None:
        try:
            self.start_match(self.service.quick_match())
        except (OSError, ValueError) as error:
            self.notify(str(error), title="Cannot start Quick Play", severity="error")

    def start_match(self, match: PreparedMatch[ActionT], pace: float = 0.0) -> None:
        if self._match_running():
            raise RuntimeError("finish the current match before starting another")
        self.push_screen(MatchScreen(self, match, pace, self.service.human_actions))

    def _match_running(self) -> bool:
        screen = self.screen
        return isinstance(screen, MatchScreen) and not screen.ready_to_close

    def return_home(self) -> None:
        if self._match_running():
            return
        while len(self.screen_stack) > 2:
            self.pop_screen()

    def exit_application(self, code: int = 0) -> None:
        if isinstance(self.screen, MatchScreen) and not self.screen.ready_to_close:
            self.screen.request_exit(code)
        else:
            self.exit(code)

    def action_interrupt(self) -> None:
        self.exit_application(130)

    @override
    async def action_quit(self) -> None:
        self.exit_application()
