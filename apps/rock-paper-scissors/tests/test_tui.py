"""Real headless screen flows reuse the single match runtime and finish its thread."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from textual.widgets import Input

from game_cli.tui.application import MatrixTui
from game_cli.tui.game_view import TuiGameView
from game_cli.tui.history_view import TuiHistoryView
from game_cli.tui.settings import TuiSettings
from game_cli.tui.status_view import TuiStatusView
from game_cli.tui.views import TuiViews
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, CompletedSession
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.definition import LABELS
from rock_paper_scissors.game import Gesture

if TYPE_CHECKING:
    from textual.pilot import Pilot

    from game_engine.domain.choices import ChoiceCatalogue


def screen(rounds: int = 2) -> MatrixTui[Gesture]:
    app = GameApplication()
    return MatrixTui(
        app,
        app.configure(["play", "--rounds", str(rounds), "fixed", "--choice", "rock"]),
        TuiViews(TuiGameView(LABELS), TuiHistoryView(LABELS), TuiStatusView[Gesture]()),
        TuiSettings(history_limit=1),
    )


async def ready(ui: MatrixTui[Gesture], pilot: Pilot[int]) -> None:
    for _ in range(100):
        await pilot.pause(0.01)
        if (
            not ui.query_one(Input).disabled
            or ui.report is not None
            or ui.failure is not None
        ):
            return
    pytest.fail("screen did not reach its next prompt or final result")


def test_screen_retries_blank_and_invalid_then_completes_with_bounded_history() -> None:
    async def run() -> None:
        ui = screen()
        async with ui.run_test(size=(100, 35)) as pilot:
            await ready(ui, pilot)
            await pilot.press("enter")
            await ready(ui, pilot)
            assert ui.report is None and not ui.records
            await pilot.press("x", "enter")
            await ready(ui, pilot)
            assert ui.report is None and not ui.records
            await pilot.press("p", "a", "p", "e", "r", "enter")
            await ready(ui, pilot)
            await pilot.press("s", "c", "i", "s", "s", "o", "r", "s", "enter")
            await ready(ui, pilot)
            assert ui.report is not None and isinstance(
                ui.report.outcome, CompletedSession
            )
            assert ui.report.outcome.progress.completed_rounds == 2
            assert len(ui.records) == 1 and ui.records[0].decision.round_number == 2
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)
            await pilot.click("#quit-match")
        assert ui.thread_finished.is_set()

    asyncio.run(run())


@pytest.mark.parametrize("completed", [0, 1])
def test_quit_while_waiting_retains_progress_and_exits_worker(completed: int) -> None:
    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            if completed:
                await pilot.press("1", "enter")
                await ready(ui, pilot)
            ui.action_close_match()
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)
            await pilot.pause()
        assert ui.report is not None and isinstance(ui.report.outcome, CancelledSession)
        assert ui.report.outcome.progress.completed_rounds == completed

    asyncio.run(run())


def test_unmount_releases_a_worker_waiting_for_input() -> None:
    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
        assert await asyncio.to_thread(ui.thread_finished.wait, 2)

    asyncio.run(run())


@pytest.mark.parametrize("completed", [0, 1])
def test_actual_ctrl_c_retains_interrupted_reason_and_progress(completed: int) -> None:
    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            if completed:
                await pilot.press("1", "enter")
                await ready(ui, pilot)
            await pilot.press("ctrl+c")
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)
            await pilot.pause()
        assert ui.report is not None and isinstance(ui.report.outcome, CancelledSession)
        assert ui.report.outcome.reason is CancellationReason.INTERRUPTED
        assert ui.report.outcome.progress.completed_rounds == completed
        assert ui.return_value == 130

    asyncio.run(run())


def test_stale_widget_submission_cannot_advance_the_next_round() -> None:
    from game_cli.tui.prompt_field import PromptField, PromptSubmitted

    async def run() -> None:
        ui = screen(3)
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            field = ui.query_one(PromptField)
            assert field.token is not None
            delayed = PromptSubmitted(field, field.token, "paper")
            await pilot.press("p", "a", "p", "e", "r", "enter")
            await ready(ui, pilot)
            assert len(ui.records) == 1
            assert ui.records[-1].decision.round_number == 1
            ui.on_prompt_submitted(delayed)
            await pilot.pause()
            assert ui.records[-1].decision.round_number == 1 and ui.report is None
            ui.action_close_match()
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)

    asyncio.run(run())


def test_final_report_arriving_after_widgets_unmount_is_retained() -> None:
    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            await ui.query_one(Input).remove()
            ui.action_close_match()
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)
            await pilot.pause()
        assert ui.report is not None and isinstance(ui.report.outcome, CancelledSession)
        assert ui.report.outcome.progress.completed_rounds == 0
        assert ui.failure is None

    asyncio.run(run())


def test_history_reconciles_a_round_committed_before_feedback_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typing import override

    from game_cli.opponent import ConfiguredOpponent
    from game_engine.contracts.feedback.base import FeedbackReceiver
    from game_engine.domain.feedback import PolicyFeedback, RoundCompleted
    from game_engine.domain.outcomes import FailedSession
    from rock_paper_scissors.commands import PlayCommand
    from rock_paper_scissors.game import Observation

    class BrokenFeedback(FeedbackReceiver[PolicyFeedback[Observation, Gesture]]):
        @override
        def receive(self, feedback: PolicyFeedback[Observation, Gesture], /) -> None:
            if isinstance(feedback, RoundCompleted):
                raise RuntimeError("feedback unavailable")

    original = PlayCommand.build_opponent

    def broken(
        command: PlayCommand,
        catalogue: ChoiceCatalogue[Gesture],
        seed: int | None = None,
    ) -> ConfiguredOpponent[Gesture]:
        configured = original(command, catalogue, seed)
        return ConfiguredOpponent(configured.policy, (BrokenFeedback(),))

    monkeypatch.setattr(PlayCommand, "build_opponent", broken)

    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            await pilot.press("1", "enter")
            await ready(ui, pilot)
            assert ui.report is not None and isinstance(
                ui.report.outcome, FailedSession
            )
            assert ui.report.outcome.progress.completed_rounds == 1
            assert len(ui.records) == 1 and ui.records[0].decision.round_number == 1
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)

    asyncio.run(run())


def test_worker_exception_disables_input_and_can_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typing import Never

    from game_cli.application import GameApplication as MatrixApplication

    def crash(*args: object, **kwargs: object) -> Never:
        raise RuntimeError("assembly unavailable")

    monkeypatch.setattr(MatrixApplication, "play", crash)

    async def run() -> None:
        ui = screen()
        async with ui.run_test() as pilot:
            await ready(ui, pilot)
            assert isinstance(ui.failure, RuntimeError)
            assert ui.query_one(Input).disabled
            assert await asyncio.to_thread(ui.thread_finished.wait, 2)
            ui.action_close_match()

    asyncio.run(run())
