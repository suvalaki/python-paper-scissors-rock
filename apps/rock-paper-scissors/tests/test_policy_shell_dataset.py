"""Start finite recorded-opponent matches from the interactive setup screens."""

import asyncio
from pathlib import Path
from typing import Literal

import pytest
from shell_tests.support import click, finished, match_screen, prompt, shell
from textual.widgets import Button, Checkbox, Input, Select, Static

from game_cli.tui.shell.watch_setup import WatchSetupScreen
from game_engine.domain.outcomes import CompletedSession

EXAMPLE = Path(__file__).resolve().parents[3] / "docs/examples/fixed-rock.json"


@pytest.mark.parametrize("mode", ["play", "watch"])
def test_correct_invalid_dataset_then_finish_selected_partition(
    tmp_path: Path, mode: Literal["play", "watch"]
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 48)) as pilot:
            assert await click(pilot, f"#{mode}")
            setup = app.screen
            assert await click(pilot, "#use-dataset")
            await pilot.press("f5")
            assert app.screen is setup
            message = setup.query_one("#setup-message", Static)
            assert "dataset file" in str(message.content).lower()

            setup.query_one("#dataset-path", Input).value = str(EXAMPLE)
            setup.query_one("#dataset-partition", Select).value = "validation"
            start = setup.query_one("#dataset-start", Input)
            start.value = "3"  # The validation partition has only three rows.
            await pilot.press("f5")
            assert app.screen is setup
            assert "start" in str(message.content).lower()
            start.value = "1"

            if isinstance(setup, WatchSetupScreen):
                setup.first.value = "fixed-paper"
                setup.query_one("#pace", Input).value = "0"
                setup.query_one("#until-exit", Checkbox).value = False
                setup.query_one("#rounds", Input).value = "1"
            else:
                assert setup.query_one("#random-opponent", Button).disabled

            await pilot.press("f5")
            match = match_screen(app)
            if mode == "play":
                for key in ("p", "s"):
                    await prompt(pilot, match)
                    await pilot.press(key)
            await finished(pilot, match)
            assert match.report is not None
            assert isinstance(match.report.outcome, CompletedSession)
            result = match.state.statistics.snapshot()
            assert result.players.first.wins == 1
            assert result.players.first.losses == (1 if mode == "play" else 0)
            assert result.completed_rounds == (2 if mode == "play" else 1)

    asyncio.run(run())
