"""Continuous and spectator matches preserve state, controls and final reports."""

import asyncio
from pathlib import Path

import pytest
from shell_tests.support import (
    click,
    finished,
    match_screen,
    prompt,
    shell,
    submit,
    wait_for,
)
from textual.containers import Horizontal
from textual.widgets import Checkbox, Input, Static

from game_cli.contracts.base import PresentationFactory, TextInput, TextOutput
from game_cli.experience.matrix_match import MatrixMatch
from game_cli.game import Observation
from game_cli.sessions.control import PlaybackControl
from game_cli.sessions.states import Paused
from game_cli.tui.messages import MatchFinished, OutcomePresented, RoundPresented
from game_cli.tui.shell.home import HomeScreen
from game_cli.tui.shell.match_screen import MatchScreen
from game_cli.tui.shell.setup import SetupScreen
from game_cli.tui.shell.watch_setup import WatchSetupScreen
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, RecordedProgress
from game_engine.domain.state import MatrixState
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit
from game_engine.runtime.session import SessionPlan
from rps_game_definition.game import Gesture


def test_direct_watch_advances_when_mount_yields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mount = MatchScreen.on_mount

    async def yielding_mount(screen: MatchScreen[Gesture]) -> None:
        mount(screen)
        # Allow a worker scheduled during Mount to attempt its first delivery.
        await asyncio.sleep(0.1)

    monkeypatch.setattr(MatchScreen, "on_mount", yielding_mount)

    async def run() -> None:
        app = shell(tmp_path)
        app.initial = app.service.watch_match(
            "mirror-last", "counter-last", UntilExit(), seed=None
        )
        app.initial_pace = 0.5
        async with app.run_test() as pilot:
            match = match_screen(app)
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds >= 2
            )
            await pilot.press("escape")
            await finished(pilot, match)

    asyncio.run(run())


def test_foreign_session_messages_do_not_corrupt_a_new_continuous_match(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            app.start_match(app.service.named_match("fixed-rock", FixedRounds(1), None))
            old = match_screen(app)
            await prompt(pilot, old)
            await submit(pilot, old, "paper")
            await finished(pilot, old)
            assert old.report is not None
            old_report = old.report
            assert isinstance(old_report.outcome.progress, RecordedProgress)
            record = old_report.outcome.progress.last_record
            await click(pilot, "#back-home")
            await click(pilot, "#play")
            assert isinstance(app.screen, SetupScreen)
            app.screen.query_one("#until-exit", Checkbox).value = True
            await click(pilot, "#play-selected")
            current = match_screen(app)
            await prompt(pilot, current)
            current.post_message(RoundPresented(record))
            current.post_message(OutcomePresented(old_report.outcome))
            current.post_message(MatchFinished(old_report))
            await pilot.pause()
            assert current.report is None
            assert current.state.statistics.snapshot().completed_rounds == 0
            session = current.state.session
            await submit(pilot, current, "paper")
            await prompt(pilot, current)
            assert current.state.session == session
            assert current.state.statistics.snapshot().completed_rounds == 1
            await click(pilot, "#stop-match")
            await finished(pilot, current)
            assert current.report is not None
            assert isinstance(current.report.outcome, CancelledSession)
            assert current.report.outcome.progress.completed_rounds == 1

    asyncio.run(run())


def test_spectator_pause_step_pace_and_stop_are_real_round_controls(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#watch")
            assert isinstance(app.screen, WatchSetupScreen)
            app.screen.first.value = "fixed-rock"
            app.screen.second.value = "fixed-paper"
            app.screen.query_one("#pace", Input).value = "60"
            app.screen.query_one("#until-exit", Checkbox).value = True
            await click(pilot, "#watch-pair")
            match = match_screen(app)
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 1
            )
            await click(pilot, "#pause")
            assert isinstance(match.control.state, Paused)
            await click(pilot, "#step")
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 2
            )
            await pilot.pause(0.05)
            assert match.state.statistics.snapshot().completed_rounds == 2
            match.query_one("#match-pace", Input).value = "0.8"
            await click(pilot, "#set-pace")
            assert match.control.pace_seconds == 0.8
            await click(pilot, "#step")
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 3
            )
            await click(pilot, "#stop-match")
            await finished(pilot, match)
            assert match.report is not None and isinstance(
                match.report.outcome, CancelledSession
            )
            assert match.state.statistics.snapshot().players.second.wins == 3
            assert "Always paper" in str(
                match.query_one("#match-information", Static).content
            )
            await click(pilot, "#back-home")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())


@pytest.mark.parametrize("completed", [0, 1])
def test_ctrl_c_retains_the_report_and_stops_the_actual_worker(
    tmp_path: Path, completed: int
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=5)
        async with app.run_test(size=(110, 40)) as pilot:
            match = match_screen(app)
            await prompt(pilot, match)
            if completed:
                await submit(pilot, match, "paper")
                await prompt(pilot, match)
            await pilot.press("ctrl+c")
            await wait_for(pilot, match.thread_finished.is_set)
            await pilot.pause(0.1)
        assert match.thread_finished.is_set()
        assert match.report is not None
        assert isinstance(match.report.outcome, CancelledSession)
        assert match.report.outcome.reason is CancellationReason.INTERRUPTED
        assert match.report.outcome.progress.completed_rounds == completed
        assert app.return_value == 130

    asyncio.run(run())


def test_worker_failure_exposes_only_terminal_navigation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_build(
        self: MatrixMatch[Gesture],
        source: TextInput,
        output: TextOutput,
        presentation: PresentationFactory[Gesture],
        control: PlaybackControl,
    ) -> SessionPlan[MatrixState[Gesture], Observation[Gesture], Gesture]:
        raise RuntimeError("fixture build failed")

    monkeypatch.setattr(MatrixMatch, "build", fail_build)

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            app.start_match(app.service.named_match("fixed-rock", FixedRounds(1), None))
            match = match_screen(app)
            await wait_for(pilot, lambda: match.failure is not None)
            await wait_for(pilot, lambda: match.ready_to_close)
            await pilot.pause(0.06)
            assert not match.query_one("#match-controls", Horizontal).display
            assert not match.query_one("#pace-controls", Horizontal).display
            message = str(match.message.content)
            match.resume()
            assert str(match.message.content) == message
            assert "fixture build failed" in message
            await click(pilot, "#back-home")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())
