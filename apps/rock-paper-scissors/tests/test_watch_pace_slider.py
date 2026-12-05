"""Setup and real paused playback compose the same numeric/slider pace control."""

import asyncio
from pathlib import Path

import pytest
from shell_tests.support import finished, match_screen, shell, wait_for
from textual.widgets import Button, Input

from game_cli.sessions.states import Paused, Stopped
from game_cli.tui.horizontal_slider import HorizontalSlider
from game_cli.tui.shell.watch_setup import WatchSetupScreen
from game_engine.duration.until_exit import UntilExit


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_setup_slider_and_live_pace_preserve_pause_and_cleanup(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=size) as pilot:
            await pilot.press("w")
            assert isinstance(app.screen, WatchSetupScreen)
            slider = app.screen.query_one("#pace-slider", HorizontalSlider)
            slider.scroll_visible(immediate=True)
            slider.focus()
            await pilot.press("home", "right", "right")
            assert app.screen.query_one("#pace", Input).value == "0.013"
            await pilot.press("escape")
            app.start_match(
                app.service.watch_match("fixed-rock", "fixed-paper", UntilExit(), 1),
                60,
            )
            match = match_screen(app)
            await wait_for(pilot, lambda: bool(match.state.recent))
            match.pause()
            await pilot.pause(0.1)
            rounds = match.state.statistics.snapshot().completed_rounds
            live = match.query_one("#match-pace-slider", HorizontalSlider)
            live.focus()
            await pilot.press("home", "right", "right")
            assert match.control.pace_seconds == 0.013
            assert isinstance(match.control.state, Paused)
            assert match.query_one("#match-pace", Input).value == "0.013"
            number = match.query_one("#match-pace", Input)
            number.value = "150"
            await pilot.pause()
            await pilot.click("#set-pace")
            assert match.control.pace_seconds == 150
            assert number.value == "150" and live.range_label == ">100"
            number.value = "-"
            await pilot.click("#set-pace")
            assert match.control.pace_seconds == 150
            live.focus()
            await pilot.press("end")
            assert number.value == "100" and match.control.pace_seconds == 100
            await pilot.pause(0.1)
            assert isinstance(match.control.state, Paused)
            assert match.state.statistics.snapshot().completed_rounds == rounds
            assert live.region.bottom <= size[1]
            assert live.region.y == number.region.y + 1
            await pilot.mouse_down(live, offset=(live.track_width // 2, 0))
            assert app.mouse_captured is live
            assert match.control.pace_seconds == 1
            assert isinstance(match.control.state, Paused)
            await pilot.press("escape")
            await finished(pilot, match)
            assert match.thread_finished.is_set()
            assert isinstance(match.control.state, Stopped)
            assert app.mouse_captured is None
            assert match.query_one("#back-home", Button).disabled is False

    asyncio.run(run())
