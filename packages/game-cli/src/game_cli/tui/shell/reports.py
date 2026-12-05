"""Existing reports are inspected without launching benchmark workers."""

from collections.abc import Hashable
from pathlib import Path
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input

from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.report_view import TuiReportView


class ReportScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.view = TuiReportView()
        self.content = self.view.widget
        self.content.update("Choose an existing pyperf or diagnostic JSON report.")

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(classes="fields"):
            yield Input(placeholder="Existing report path", id="report-path")
            yield Button("Open report", id="open-report")
        with VerticalScroll():
            yield self.content
        yield Button("Back", id="back")
        yield Footer()

    @on(Button.Pressed, "#open-report")
    def open(self) -> None:
        try:
            value = self.query_one("#report-path", Input).value.strip()
            if not value:
                raise ValueError("a report path is required")
            self.view.present(self.controller.service.report(Path(value)))
        except (OSError, ValueError, ImportError) as error:
            self.content.update(f"Cannot open report: {error}")

    @on(Button.Pressed, "#back")
    def close(self) -> None:
        self.controller.close_page()
