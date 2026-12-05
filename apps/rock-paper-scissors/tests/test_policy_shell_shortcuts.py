"""Play and Watch offer distinct forms and context-specific keyboard actions."""

import asyncio
from pathlib import Path

import pytest
from shell_tests.support import click, finished, match_screen, shell, wait_for
from textual.widgets import Checkbox, Input

from game_cli.sessions.states import Paused
from game_cli.tui.shell.home import HomeScreen
from game_cli.tui.shell.play_setup import PlaySetupScreen
from game_cli.tui.shell.watch_setup import WatchSetupScreen


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_home_play_watch_shortcuts_open_distinct_forms(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=size) as pilot:
            assert await click(pilot, "#play")
            assert isinstance(app.screen, PlaySetupScreen)
            assert not app.screen.query("#first-policy, #pace, #watch-pair")
            assert app.screen.query_one("#second-policy")
            assert app.screen.query_one("#play-selected").region.bottom <= size[1]
            await pilot.press("escape", "w")
            assert isinstance(app.screen, WatchSetupScreen)
            assert not app.screen.query("#play-selected, #random-opponent")
            assert app.screen.query_one("#first-policy")
            assert app.screen.query_one("#second-policy")
            assert app.screen.query_one("#watch-pair").region.bottom <= size[1]
            await pilot.press("escape", "p")
            assert isinstance(app.screen, PlaySetupScreen)
            app.screen.query_one("#seed", Input).focus()
            await pilot.press("1", "7")
            assert app.screen.query_one("#seed", Input).value == "17"
            await pilot.press("escape")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())


def test_watch_shortcuts_pause_step_resume_and_stop_the_real_worker(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("w")
            assert isinstance(app.screen, WatchSetupScreen)
            app.screen.first.value, app.screen.second.value = (
                "fixed-rock",
                "fixed-paper",
            )
            app.screen.query_one("#pace", Input).value = "60"
            app.screen.query_one("#until-exit", Checkbox).value = True
            await pilot.press("f5")
            match = match_screen(app)
            assert not match.query("#move-1, #move-2, #move-3")
            assert not match.choice.display
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 1
            )
            await pilot.press("space")
            assert isinstance(match.control.state, Paused)
            await pilot.press("n")
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 2
            )
            await pilot.pause(0.1)
            assert match.state.statistics.snapshot().completed_rounds == 2
            pace = match.query_one("#match-pace", Input)
            pace.focus()
            await pilot.press("n", "space")
            assert isinstance(match.control.state, Paused)
            assert match.state.statistics.snapshot().completed_rounds == 2
            match.set_focus(match.query_one("#resume"))
            await pilot.press("space")
            assert not isinstance(match.control.state, Paused)
            await pilot.press("escape")
            await finished(pilot, match)
            assert match.state.statistics.snapshot().players.second.wins == 2
            await pilot.press("escape")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())
