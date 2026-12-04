"""A screen over existing views and one synchronous match-runtime worker."""

from collections import deque
from collections.abc import Hashable
from dataclasses import replace
from io import StringIO
from threading import Event
from typing import TYPE_CHECKING, ClassVar, override

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Footer, Header, Static

from game_cli.application import GameApplication
from game_cli.callbacks.events import GameCallbackEvent
from game_cli.cli import exit_code
from game_cli.commands.play import PlayCommand
from game_cli.game import Record
from game_cli.tui.input import PromptInput
from game_cli.tui.messages import (
    GameMessage,
    InputRejected,
    MatchCrashed,
    MatchFinished,
    MatchInterrupted,
    MatchStopped,
    OutcomePresented,
    PromptRequested,
    RoundPresented,
)
from game_cli.tui.presentation import TuiPresentationFactory
from game_cli.tui.prompt_field import PromptField, PromptSubmitted
from game_cli.tui.report import SessionReport
from game_cli.tui.settings import TuiSettings
from game_cli.tui.views import TuiViews
from game_engine.callbacks.combined import CombinedCallbacks
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.domain.outcomes import RecordedProgress

if TYPE_CHECKING:
    from game_engine.runtime.results import RunReport


class MatrixTui[ActionT: Hashable](App[int]):
    CSS = """
    #game-view, #status-view { border: round $accent; height: auto; padding: 1; }
    #history-panel { border: round $secondary; height: 1fr; }
    #history-view { height: auto; }
    #controls { height: auto; }
    #diagnostics { height: auto; color: $warning; }
    Input { margin-bottom: 1; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "close_match", "Quit match", priority=False),
        Binding("ctrl+c", "interrupt", "Quit match", priority=True),
    ]

    def __init__(
        self,
        application: GameApplication[ActionT],
        command: PlayCommand[ActionT],
        views: TuiViews[ActionT],
        settings: TuiSettings,
        title: str = "Matrix game",
    ) -> None:
        super().__init__()
        self.title = title
        self.views, self.command = views, command
        self.source = PromptInput()
        self.thread_finished = Event()
        self.report: RunReport[Record[ActionT]] | None = None
        self.failure: Exception | None = None
        self._exit_requested = Event()
        self._exit_override: int | None = None
        self._choice = PromptField()
        self._diagnostics = Static(
            "Waiting for the match.", id="diagnostics", markup=False
        )
        self.records: deque[Record[ActionT]] = deque(maxlen=settings.history_limit)
        self._reports = SessionReport[ActionT]()
        reports = CallbackDispatcher[GameCallbackEvent[ActionT]]((self._reports,))
        self._session_callbacks = CombinedCallbacks[GameCallbackEvent[ActionT]](
            (reports,)
            if application.callbacks is None
            else (application.callbacks, reports)
        )
        definition = replace(
            application.definition,
            presentation=TuiPresentationFactory[ActionT](self.source, self),
        )
        self._application = GameApplication(
            definition, application.configuration, self._session_callbacks
        )

    def send_game_message(self, message: GameMessage[ActionT], /) -> bool:
        return self.post_message(message)

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        yield self.views.game.widget
        with VerticalScroll(id="history-panel"):
            yield self.views.history.widget
        yield self.views.status.widget
        yield self._diagnostics
        yield self._choice
        with Horizontal(id="controls"):
            yield Button("Quit / Close", id="quit-match")
        yield Footer()

    def on_mount(self) -> None:
        self.run_worker(self._play, thread=True, exit_on_error=False)

    def _play(self) -> None:
        try:
            report = self._application.play(self.command, self.source, StringIO())
            self.post_message(MatchFinished(report))
        except SystemExit as stopped:
            code = (
                stopped.code
                if isinstance(stopped.code, int)
                else int(stopped.code is not None)
            )
            self.post_message(MatchStopped(code))
        except KeyboardInterrupt:
            self._exit_requested.set()
            self._exit_override = 130
            if self._reports.report is None:
                self.send_game_message(MatchInterrupted())
            else:
                report = replace(
                    self._reports.report,
                    callback_diagnostics=self._session_callbacks.diagnostics(),
                )
                self.send_game_message(MatchFinished(report))
        except Exception as failure:
            self.post_message(MatchCrashed(failure))
        finally:
            self.source.close()
            self.thread_finished.set()

    def on_prompt_requested(self, message: PromptRequested[ActionT]) -> None:
        if not self._presenting():
            self.source.close()
            return
        self.views.game.present(message.observation)
        self._choice.request(message.token)

    def on_prompt_submitted(self, message: PromptSubmitted) -> None:
        self.source.submit(message.token, message.value)

    def on_input_rejected(self, message: InputRejected) -> None:
        if self._presenting():
            self._diagnostics.update("Invalid choice. Enter a listed name or number.")

    def _presenting(self) -> bool:
        widgets = (
            self._choice,
            self._diagnostics,
            self.views.game.widget,
            self.views.history.widget,
            self.views.status.widget,
        )
        return not self._exit_requested.is_set() and all(
            widget.is_mounted for widget in widgets
        )

    def _record(self, record: Record[ActionT]) -> None:
        if not self.records or self.records[-1].decision != record.decision:
            self.records.append(record)
            if self._presenting():
                self.views.history.present(tuple(self.records))

    def on_round_presented(self, message: RoundPresented[ActionT]) -> None:
        self._record(message.record)
        if self._presenting():
            self._diagnostics.update("")

    def on_outcome_presented(self, message: OutcomePresented[ActionT]) -> None:
        if self._presenting():
            self.views.status.present(message.outcome)

    def on_match_finished(self, message: MatchFinished[ActionT]) -> None:
        self.report = message.report
        progress = message.report.outcome.progress
        if isinstance(progress, RecordedProgress):
            self._record(progress.last_record)
        if self._presenting():
            self.views.status.present(message.report.outcome)
            self._choice.disabled = True
            detail = "\n".join(item.message for item in message.report.diagnostics)
            self._diagnostics.update(detail or "Match finished. Press Quit / Close.")
        if self._exit_requested.is_set():
            self.exit(
                self._exit_override
                if self._exit_override is not None
                else exit_code(message.report)
            )

    def on_match_crashed(self, message: MatchCrashed) -> None:
        self.failure = message.failure
        if self._presenting():
            self._choice.disabled = True
            self._diagnostics.update(f"Application error: {message.failure}")
        if self._exit_requested.is_set():
            self.exit(1)

    def on_match_stopped(self, message: MatchStopped) -> None:
        self.exit(message.code)

    def on_match_interrupted(self, message: MatchInterrupted) -> None:
        self.exit(130)

    def on_button_pressed(self, message: Button.Pressed) -> None:
        self.action_close_match()

    def action_close_match(self) -> None:
        self._exit_requested.set()
        self.source.close()
        if self.report is not None:
            self.exit(
                self._exit_override
                if self._exit_override is not None
                else exit_code(self.report)
            )
        elif self.failure is not None:
            self.exit(1)

    def action_interrupt(self) -> None:
        self._exit_override = 130
        self.source.interrupt()
        self.action_close_match()

    @override
    async def action_quit(self) -> None:
        self.action_close_match()

    def on_unmount(self) -> None:
        self._exit_requested.set()
        self.source.close()
