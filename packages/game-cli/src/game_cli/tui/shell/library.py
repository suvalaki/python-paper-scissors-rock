"""The policy table queries the shared resolved library and reloads it explicitly."""

from collections.abc import Hashable
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Static

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.library_view import TuiPolicyLibraryView


class LibraryScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.view = TuiPolicyLibraryView[ActionT]()
        self.table = self.view.widget
        self.description = Static("", id="library-description", markup=False)
        self.message = Static(
            "Select a row to inspect its configuration.",
            id="library-message",
            markup=False,
        )

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        yield self.table
        yield self.description
        yield self.message
        with Horizontal(classes="actions"):
            yield Button("New policy", id="new-policy")
            yield Button("Reload", id="reload")
            yield Button("Import", id="import-policy")
            yield Button("Back", id="back")
        yield Footer()

    def _rows(self) -> None:
        self.view.present(self.controller.service.library.entries)

    def on_mount(self) -> None:
        self._rows()

    def on_screen_resume(self) -> None:
        if self.table.columns:
            self._rows()

    @on(DataTable.RowSelected)
    def select_policy(self, event: DataTable.RowSelected) -> None:
        identity = event.row_key.value
        if identity is not None:
            self.controller.open_details(identity)

    @on(DataTable.RowHighlighted)
    def highlight_policy(self, event: DataTable.RowHighlighted) -> None:
        identity = event.row_key.value
        if identity is not None:
            try:
                self.description.update(
                    self.controller.service.library.entry(identity).description
                )
            except ValueError:
                self.description.update("")

    @on(Button.Pressed, "#new-policy")
    def new_policy(self) -> None:
        self.controller.open_create_policy()

    @on(Button.Pressed, "#reload")
    def reload(self) -> None:
        try:
            self.controller.service.reload()
            self._rows()
            self.message.update("Library reloaded.")
        except (OSError, ValueError) as error:
            self.message.update(f"Cannot reload: {error}")

    @on(Button.Pressed, "#import-policy")
    def import_policy(self) -> None:
        self.controller.open_import()

    @on(Button.Pressed, "#back")
    def close(self) -> None:
        self.controller.close_page()
