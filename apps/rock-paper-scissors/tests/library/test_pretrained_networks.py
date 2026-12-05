"""Both pretrained policies use the shared CLI/TUI catalogue and match runtime."""

import asyncio
import json
from pathlib import Path

import pytest
from shell_tests.support import finished, match_screen, shell

from game_engine.duration.fixed import FixedRounds
from rock_paper_scissors.cli import main


def test_console_watch_runs_pretrained_opponents(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        main(
            [
                "watch",
                "--first",
                "ppo-pretrained",
                "--second",
                "dqn-pretrained",
                "--rounds",
                "10",
                "--pace",
                "0",
                "--format",
                "json",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["completed_rounds"] == 10
    assert data["match"]["participants"]["first"]["id"] == "ppo-pretrained"
    assert data["match"]["participants"]["second"]["id"] == "dqn-pretrained"


def test_tui_watch_completes_with_reversed_seats(tmp_path: Path) -> None:

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(120, 42)) as pilot:
            prepared = app.service.watch_match(
                "dqn-pretrained", "ppo-pretrained", FixedRounds(4), 42
            )
            app.start_match(prepared, pace=0)
            screen = match_screen(app)
            await finished(pilot, screen)
            assert screen.report is not None
            assert screen.report.outcome.progress.completed_rounds == 4

    asyncio.run(run())
