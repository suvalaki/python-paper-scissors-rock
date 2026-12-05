"""A slower supported view cannot accumulate an unbounded spectator backlog."""

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock, Timer
from time import monotonic, sleep
from typing import override

import pytest
from shell_tests.support import finished, match_screen, shell

import game_cli.tui.shell.match_screen as screen_module
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.tui.messages import GameMessage, RoundPresented
from game_cli.tui.shell.match_screen import MatchScreen
from game_cli.tui.shell.statistics_view import TuiStatisticsView
from game_engine.duration.until_exit import UntilExit
from rps_game_definition.game import Gesture


@dataclass
class DeliveryCounts:
    sent: int = 0
    largest_gap: int = 0
    lock: Lock = field(default_factory=Lock)

    def publish(self) -> None:
        with self.lock:
            self.sent += 1

    def observe(self, displayed: int) -> None:
        with self.lock:
            self.largest_gap = max(self.largest_gap, self.sent - displayed)


def test_zero_pace_continuous_watch_is_backpressured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    counts = DeliveryCounts()
    original_send = MatchScreen.send_game_message

    class SlowStatisticsView(TuiStatisticsView[Gesture]):
        @override
        def present(
            self, model: SessionStatistics[Gesture] | StatisticsUnavailable, /
        ) -> None:
            sleep(0.005)
            if isinstance(model, SessionStatistics):
                counts.observe(model.completed_rounds)
            super().present(model)

    def tracked_send(
        self: MatchScreen[Gesture], message: GameMessage[Gesture], /
    ) -> bool:
        if isinstance(message, RoundPresented):
            counts.publish()
        return original_send(self, message)

    monkeypatch.setattr(screen_module, "TuiStatisticsView", SlowStatisticsView)
    monkeypatch.setattr(MatchScreen, "send_game_message", tracked_send)

    async def scenario() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(120, 42)) as pilot:
            match = app.service.watch_match(
                "fixed-rock", "fixed-paper", UntilExit(), 17
            )
            app.start_match(match, pace=0)
            screen = match_screen(app)
            timer = Timer(0.25, screen.control.stop)
            started = monotonic()
            timer.start()
            try:
                await finished(pilot, screen)
            finally:
                timer.cancel()
                screen.stop()
            assert monotonic() - started < 3
            assert screen.report is not None
            statistics = screen.state.snapshot()
            assert isinstance(statistics, SessionStatistics)
            assert (
                statistics.completed_rounds
                == screen.report.outcome.progress.completed_rounds
            )
            assert statistics.completed_rounds == counts.sent
            assert counts.sent > 0
            assert counts.largest_gap <= 1
            assert screen.ready_to_close

    asyncio.run(scenario())
