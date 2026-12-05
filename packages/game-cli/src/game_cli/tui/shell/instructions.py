"""Rules remain accessible without starting a match."""

from collections.abc import Hashable
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.instructions_view import TuiInstructionsView


class InstructionsScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.view = TuiInstructionsView()

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield self.view.widget
            yield Button("Back", id="back")
        yield Footer()

    def on_mount(self) -> None:
        self.view.present(self.controller.service.tui_instructions_model)

    @on(Button.Pressed, "#back")
    def close(self) -> None:
        self.controller.close_page()
