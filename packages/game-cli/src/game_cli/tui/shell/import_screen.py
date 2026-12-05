"""Import uses the same typed preview and atomic apply service as CLI commands."""

from collections.abc import Hashable
from pathlib import Path
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, Static

from game_cli.experience.import_preview import PlainImportPreviewView
from game_cli.library.models import ImportPreview
from game_cli.tui.shell.base import ApplicationNavigator


class ImportScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.preview: ImportPreview[DefinitionT] | None = None
        self.message = Static(
            "Select a TOML definition file or an exported inference table.",
            id="import-message",
            markup=False,
        )

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll():
            yield Label("Source file")
            yield Input(
                placeholder="TOML manifest or saved table JSON", id="import-source"
            )
            yield Label("Writable user manifest")
            yield Input(str(self.controller.service.import_target), id="import-target")
            with Horizontal(classes="fields"):
                yield Input(placeholder="ID for a table import", id="import-id")
                yield Input(
                    placeholder="Display label for a table import", id="import-label"
                )
            with Horizontal(classes="actions"):
                yield Button("Validate manifest", id="validate-manifest")
                yield Button("Validate table", id="validate-table")
            yield self.message
            with Horizontal(classes="actions"):
                yield Button(
                    "Import validated entries",
                    id="apply-import",
                    variant="primary",
                    disabled=True,
                )
                yield Button("Back", id="back")
        yield Footer()

    def _paths(self) -> tuple[Path, Path]:
        source = self.query_one("#import-source", Input).value.strip()
        target = self.query_one("#import-target", Input).value.strip()
        if not source or not target:
            raise ValueError("source and target paths are required")
        return Path(source), Path(target)

    def _show(self, preview: ImportPreview[DefinitionT]) -> None:
        self.preview = preview
        self.message.update(PlainImportPreviewView[DefinitionT]().present(preview))
        self.query_one("#apply-import", Button).disabled = False

    def _failure(self, error: Exception) -> None:
        self.preview = None
        self.message.update(f"Cannot import: {error}")
        self.query_one("#apply-import", Button).disabled = True

    @on(Input.Changed)
    def changed(self, event: Input.Changed) -> None:
        if event.input.id in {
            "import-source",
            "import-target",
            "import-id",
            "import-label",
        }:
            self.preview = None
            self.query_one("#apply-import", Button).disabled = True

    @on(Button.Pressed, "#validate-manifest")
    def validate_manifest(self) -> None:
        try:
            self._show(self.controller.service.preview_manifest(*self._paths()))
        except (OSError, ValueError) as error:
            self._failure(error)

    @on(Button.Pressed, "#validate-table")
    def validate_table(self) -> None:
        try:
            source, target = self._paths()
            identity = self.query_one("#import-id", Input).value
            label = self.query_one("#import-label", Input).value
            self._show(
                self.controller.service.preview_table(source, identity, label, target)
            )
        except (OSError, ValueError) as error:
            self._failure(error)

    @on(Button.Pressed, "#apply-import")
    def apply(self) -> None:
        if self.preview is None:
            return
        try:
            self.controller.service.apply_import(self.preview)
            self.message.update("Imported successfully. The policy library is updated.")
            self.preview = None
            self.query_one("#apply-import", Button).disabled = True
        except (OSError, ValueError) as error:
            self._failure(error)

    @on(Button.Pressed, "#back")
    def close(self) -> None:
        self.controller.close_page()
