"""One match worker drives shared views, with explicit session-bound messages."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, ClassVar, override

from rich.text import Text
from textual import events, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Static

from game_cli.experience.match import PreparedMatch
from game_cli.experience.models import HumanIdentity, SessionSummary
from game_cli.experience.outcome_heading import outcome_heading
from game_cli.experience.state import MatchState
from game_cli.interaction.base import HumanActions
from game_cli.interaction.text_only import TextOnlyHumanActions
from game_cli.sessions.control import PlaybackControl
from game_cli.sessions.states import Paused, Stopped
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.statistics.trends import OutcomeBarModel
from game_cli.tui.game_view import TuiGameView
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
from game_cli.tui.pace_input import PaceInput
from game_cli.tui.prompt_field import PromptField, PromptSubmitted
from game_cli.tui.shell.base import MatchNavigator
from game_cli.tui.shell.compact_information import CompactMatchInformationView
from game_cli.tui.shell.controls.human import HumanMatchControls
from game_cli.tui.shell.controls.spectator import SpectatorMatchControls
from game_cli.tui.shell.history_view import TuiMatchHistoryView
from game_cli.tui.shell.outcome_bars import OutcomeBarsView
from game_cli.tui.shell.spectator_view import TuiSpectatorGameView
from game_cli.tui.shell.statistics_view import TuiStatisticsView
from game_cli.tui.shell.worker import MatchWorker
from game_engine.domain.decisions import CancellationReason

if TYPE_CHECKING:
    from game_cli.game import Outcome, Record
    from game_cli.tui.shell.controls.base import MatchControls
    from game_engine.runtime.results import RunReport


class MatchScreen[ActionT: Hashable](Screen[None]):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "leave_match", "Stop / Home", priority=True),
        Binding("space", "toggle_playback", "Pause/Resume", priority=True),
        Binding("n", "step_round", "Step", priority=True),
        Binding("q", "leave_match", "Stop", show=False),
        Binding("ctrl+c", "interrupt", "Exit app", priority=True),
    ]

    def __init__(
        self,
        controller: MatchNavigator,
        match: PreparedMatch[ActionT],
        pace: float = 0.0,
        actions: HumanActions[ActionT] | None = None,
    ) -> None:
        super().__init__()
        self.controller, self.match = controller, match
        self.source = PromptInput()
        self.control = PlaybackControl(pace)
        self.state = MatchState(match.information, match.catalogue, match.history_limit)
        self._worker = MatchWorker(match, self.source, self.control, self.state, self)
        self.thread_finished = self._worker.finished
        self.statistics = TuiStatisticsView(match.information, match.labels)
        self.outcome_bars = OutcomeBarsView[ActionT]()
        self.outcome_bars.widget.tooltip = Text(
            f"P1: {match.information.participants.first.label}\n"
            f"P2: {match.information.participants.second.label}"
        )
        human = isinstance(match.information.participants.first, HumanIdentity)
        self.game = (
            TuiGameView(match.labels) if human else TuiSpectatorGameView[ActionT]()
        )
        self.choice = PromptField()
        self.controls: MatchControls[ActionT] = (
            HumanMatchControls[ActionT](
                self.choice,
                (actions or TextOnlyHumanActions[ActionT]()).for_catalogue(
                    match.catalogue
                ),
            )
            if human
            else SpectatorMatchControls[ActionT](self.choice, pace)
        )
        self.history_view = TuiMatchHistoryView(
            match.information, match.labels, match.catalogue
        )
        self.history = self.history_view.widget
        self.summary = Static("", id="match-summary", markup=False)
        self.message = Static("Preparing the match.", id="match-message", markup=False)
        self.report: RunReport[Record[ActionT]] | None = None
        self.failure: Exception | None = None
        self._exit_code: int | None = None
        self._ended_without_report = False
        self._terminal_outcome: Outcome[ActionT] | None = None

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(
            CompactMatchInformationView().present(self.match.information),
            id="match-information",
            markup=False,
        )
        yield self.game.widget
        with Horizontal(id="match-body"):
            with VerticalScroll(id="history-panel"):
                yield self.history
            with VerticalScroll(id="statistics-panel"):
                yield self.statistics.widget
                yield self.outcome_bars.widget
        yield self.message
        yield self.controls.widget
        with VerticalScroll(id="summary-panel"):
            yield self.summary
        with Horizontal(classes="actions", id="match-navigation"):
            yield Button("Back home", id="back-home", disabled=True)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#summary-panel", VerticalScroll).display = False
        self.query_one("#match-navigation", Horizontal).display = False
        self._present_statistics(self.state.snapshot())
        self.history_view.present(())
        self.query_one("#history-panel").border_title = "Rounds"
        self.query_one("#statistics-panel").border_title = "Stats & trends"
        self.query_one("#statistics-panel").border_subtitle = "Scroll for more"
        self.refresh_bindings()
        self.set_interval(0.05, self._worker_status)
        # Textual marks the screen mounted after dispatching the Mount event.
        self.call_later(self._start_worker)

    def _start_worker(self) -> None:
        self.run_worker(self._play, thread=True, exit_on_error=False)

    def send_game_message(self, message: GameMessage[ActionT], /) -> bool:
        if not self.is_mounted:
            self.source.close()
            self.control.stop()
            return False
        return self.post_message(message)

    def _play(self) -> None:
        self._worker.run()

    def _active(self) -> bool:
        return (
            self.is_mounted
            and self.report is None
            and self.failure is None
            and self._terminal_outcome is None
            and not self._ended_without_report
        )

    def _terminal_controls(self) -> None:
        self.query_one("#match-controls", Horizontal).display = False
        self.query_one("#pace-controls", Horizontal).display = False
        self.query_one("#match-navigation", Horizontal).display = True
        self.choice.disabled = True
        self.choice.display = False
        self.controls.widget.display = False
        self.refresh_bindings()

    def _accepting_input(self) -> bool:
        return self._active() and not isinstance(self.control.state, Stopped)

    @property
    def ready_to_close(self) -> bool:
        terminal = (
            self.report is not None
            or self.failure is not None
            or self._ended_without_report
        )
        return self.thread_finished.is_set() and terminal

    def _worker_status(self) -> None:
        if not self.is_mounted:
            return
        if self.ready_to_close:
            button = self.query_one("#back-home", Button)
            if button.disabled:
                button.disabled = False
                self.refresh_bindings()
            if self._exit_code is not None:
                self.controller.exit_application(self._exit_code)

    def on_prompt_requested(self, message: PromptRequested[ActionT]) -> None:
        session = message.observation.state.context.session
        if (
            self._accepting_input()
            and self.state.belongs_to(session)
            and self.controls.request_prompt(message.token)
        ):
            self.game.present(message.observation)
            if message.token.sequence == 1:
                self.message.update(self.controls.prompt_hint)

    def on_prompt_submitted(self, message: PromptSubmitted) -> None:
        if self._accepting_input() and message.field is self.choice:
            self.source.submit(message.token, message.value)

    def on_key(self, event: events.Key) -> None:
        if self._accepting_input() and self.controls.shortcut(event.key):
            event.stop()
            event.prevent_default()

    @override
    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action in ("toggle_playback", "step_round"):
            return (
                self._active()
                and isinstance(self.controls, SpectatorMatchControls)
                and not isinstance(self.focused, Input)
            )
        if action == "leave_match":
            return self._active() or self.ready_to_close
        return super().check_action(action, parameters)

    def action_toggle_playback(self) -> None:
        if isinstance(self.control.state, Paused):
            self.resume()
        else:
            self.pause()

    def action_step_round(self) -> None:
        self.step()

    def action_leave_match(self) -> None:
        if self._active():
            self.stop()
        elif self.ready_to_close:
            self.back()

    def on_input_rejected(self, message: InputRejected) -> None:
        if self._active():
            self.message.update(
                "Invalid choice. Enter a listed name or number; q exits."
            )

    def on_round_presented(self, message: RoundPresented[ActionT]) -> None:
        try:
            self._present_round(message)
        finally:
            self._worker.delivery.acknowledge(message.record.decision)

    def _present_round(self, message: RoundPresented[ActionT]) -> None:
        if not self._active() or not self.state.accept(message.record):
            return
        self.history_view.present(tuple(self.state.recent))
        self._present_statistics(self.state.snapshot())
        self.game.present(message.record.players.first.after)
        self.message.update(f"Round {message.record.decision.round_number} committed.")

    def on_outcome_presented(self, message: OutcomePresented[ActionT]) -> None:
        if self.is_mounted and self.state.belongs_to(message.outcome.session):
            self._terminal_outcome = message.outcome
            self._terminal_controls()
            summary = self.state.finish(message.outcome)
            self._present_summary(summary)

    def _present_summary(self, summary: SessionSummary[ActionT]) -> None:
        self._present_statistics(summary.statistics)
        self.history_view.present(summary.recent)
        self.summary.update(
            f"{outcome_heading(summary.outcome)} Showing {len(summary.recent)} recent rounds."
        )

    def _present_statistics(
        self, model: SessionStatistics[ActionT] | StatisticsUnavailable
    ) -> None:
        self.statistics.present(model)
        self.outcome_bars.present(OutcomeBarModel(model, self.state.trend_snapshot()))

    def on_match_finished(self, message: MatchFinished[ActionT]) -> None:
        if not self.is_mounted or not self.state.belongs_to(
            message.report.outcome.session
        ):
            return
        self.report = message.report
        self._terminal_outcome = message.report.outcome
        self._terminal_controls()
        summary = self.state.finish(message.report.outcome)
        self._present_summary(summary)
        self.query_one("#summary-panel", VerticalScroll).display = True
        self.game.widget.display = False
        diagnostics = "\n".join(item.message for item in message.report.diagnostics)
        self.message.update(
            diagnostics or "Match finished. Review the summary or return home."
        )

    def on_match_crashed(self, message: MatchCrashed) -> None:
        if self.is_mounted:
            self.failure = message.failure
            if self._exit_code == 0:
                self._exit_code = 1
            self._terminal_controls()
            self.message.update(f"Match error: {message.failure}")

    def on_match_interrupted(self, message: MatchInterrupted) -> None:
        self._exit_code = 130
        self._ended_without_report = self.report is None
        if self.is_mounted:
            self._terminal_controls()

    def on_match_stopped(self, message: MatchStopped) -> None:
        self._exit_code = message.code
        self._ended_without_report = self.report is None
        if self.is_mounted:
            self._terminal_controls()

    @on(Button.Pressed, "#pause")
    def pause(self) -> None:
        if not self._active():
            return
        self.control.pause()
        self.message.update("Pausing at the next round boundary.")

    @on(Button.Pressed, "#resume")
    def resume(self) -> None:
        if not self._active():
            return
        self.control.resume()
        self.message.update("Running.")

    @on(Button.Pressed, "#step")
    def step(self) -> None:
        if not self._active():
            return
        self.control.step()
        self.message.update("One round requested.")

    @on(Button.Pressed, "#set-pace")
    def pace(self) -> None:
        if not self._active():
            return
        try:
            self.control.set_pace(float(self.query_one("#match-pace", Input).value))
        except ValueError as error:
            self.message.update(str(error))

    @on(PaceInput.Changed, "#live-pace")
    def slider_pace(self, message: PaceInput.Changed) -> None:
        if not self._accepting_input():
            return
        if message.seconds != self.control.pace_seconds:
            self.control.set_pace(message.seconds)
        status = "Paused" if isinstance(self.control.state, Paused) else "Watching"
        self.message.update(f"{status}. Pace set to {message.seconds:g}s.")

    @on(Button.Pressed, "#stop-match")
    def stop(self) -> None:
        if not self._active():
            return
        self.control.stop()
        self.source.close()
        self._worker.delivery.close()
        self.choice.disabled = True
        self.message.update("Stopping at the next safe boundary.")

    @on(Button.Pressed, "#back-home")
    def back(self) -> None:
        if self.thread_finished.is_set():
            self.controller.return_home()

    def action_interrupt(self) -> None:
        self.request_exit(130)

    def request_exit(self, code: int) -> None:
        self._exit_code = code
        self.choice.disabled = True
        if code == 130:
            self.control.stop(CancellationReason.INTERRUPTED)
            self.source.interrupt()
        else:
            self.control.stop()
            self.source.close()
        self._worker.delivery.close()

    def on_unmount(self) -> None:
        self.control.stop()
        self.source.close()
        self._worker.delivery.close()
