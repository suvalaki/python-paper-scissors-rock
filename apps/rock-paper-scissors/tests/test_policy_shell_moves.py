"""Buttons and keys commit through the same prompt-owned match worker."""

import asyncio
from pathlib import Path
from typing import Literal

import pytest
from shell_tests.support import click, finished, match_screen, prompt, shell, wait_for
from textual.widgets import Button

from game_cli.tui.messages import PromptRequested
from game_cli.tui.prompt_field import PromptSubmitted
from game_cli.tui.shell.home import HomeScreen
from game_engine.domain.outcomes import CancelledSession


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_move_buttons_play_three_rounds_and_escape_returns_home(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=3)
        async with app.run_test(size=size) as pilot:
            match = match_screen(app)
            assert not match.query("#pause, #resume, #step, #match-pace")
            for selector in ("#move-2", "#move-1", "#move-3"):
                await prompt(pilot, match)
                assert await click(pilot, selector)
            await finished(pilot, match)
            result = match.state.statistics.snapshot()
            assert result.completed_rounds == 3
            assert result.players.first.wins == result.players.first.losses == 1
            assert result.players.first.draws == 1
            assert all(
                button.disabled for button in match.query("#move-1, #move-2, #move-3")
            )
            await pilot.press("escape")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())


@pytest.mark.parametrize("replay", ["submission", "request", "duplicate"])
def test_delayed_input_messages_keep_next_round_buttons_and_focus_usable(
    tmp_path: Path,
    replay: Literal["submission", "request", "duplicate"],
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=3)
        async with app.run_test(size=(80, 24)) as pilot:
            match = match_screen(app)
            await prompt(pilot, match)
            old_token = match.choice.token
            assert old_token is not None
            await pilot.press("p")
            await prompt(pilot, match)
            new_token = match.choice.token
            focus = match.focused
            view = str(match.game.widget.content)
            assert new_token is not None and new_token != old_token
            if replay == "submission":
                match.choice.post_message(
                    PromptSubmitted(
                        match.choice,
                        old_token,
                        "paper",
                        match.query_one("#move-3"),
                    )
                )
            else:
                match.post_message(
                    PromptRequested(
                        match.state.recent[-1].players.first.before,
                        new_token if replay == "duplicate" else old_token,
                    )
                )
            await pilot.pause(0.1)
            assert match.choice.token == new_token
            assert match.focused is focus
            assert str(match.game.widget.content) == view
            assert all(
                not button.disabled
                for button in match.query("#move-1, #move-2, #move-3")
            )
            assert match.state.statistics.snapshot().completed_rounds == 1
            assert await click(pilot, "#move-1")
            await prompt(pilot, match)
            await pilot.press("s")
            await finished(pilot, match)
            result = match.state.statistics.snapshot().players.first
            assert (result.wins, result.losses, result.draws) == (1, 1, 1)

    asyncio.run(run())


@pytest.mark.parametrize("keys", [("p", "r", "s"), ("2", "1", "3")])
def test_move_shortcuts_keep_button_focus_between_rounds(
    tmp_path: Path, keys: tuple[str, str, str]
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=3)
        async with app.run_test(size=(80, 24)) as pilot:
            match = match_screen(app)
            for key in keys:
                await prompt(pilot, match)
                assert isinstance(match.focused, Button)
                await pilot.press(key)
            await finished(pilot, match)
            result = match.state.statistics.snapshot()
            assert result.completed_rounds == 3
            assert result.players.first.wins == result.players.first.losses == 1
            assert result.players.first.draws == 1

    asyncio.run(run())


def test_human_match_uses_buttons_and_key_navigation_without_text_entry(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=2)
        async with app.run_test(size=(80, 24)) as pilot:
            match = match_screen(app)
            await prompt(pilot, match)
            assert not match.choice.display
            await pilot.press("x", "y", "z")
            assert match.state.statistics.snapshot().completed_rounds == 0
            match.set_focus(match.query_one("#move-1"))
            await pilot.press("tab")
            assert match.focused is match.query_one("#move-2")
            await pilot.press("enter")
            await prompt(pilot, match)
            await pilot.press("1")
            await finished(pilot, match)
            assert match.state.statistics.snapshot().players.first.wins == 1
            assert match.state.statistics.snapshot().players.first.draws == 1

    asyncio.run(run())


def test_focused_button_enter_space_and_double_press_claim_one_prompt(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=4)
        async with app.run_test(size=(80, 24)) as pilot:
            match = match_screen(app)
            await prompt(pilot, match)
            button = match.query_one("#move-2", Button)
            match.set_focus(button)
            await pilot.press("enter")
            await prompt(pilot, match)
            assert match.focused is button
            await pilot.press("space")
            await prompt(pilot, match)
            button.press()
            button.press()
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 3
            )
            await prompt(pilot, match)
            await pilot.pause(0.1)
            assert match.state.statistics.snapshot().completed_rounds == 3
            await pilot.press("escape")
            await finished(pilot, match)
            assert match.report is not None
            assert isinstance(match.report.outcome, CancelledSession)
            assert match.report.outcome.progress.completed_rounds == 3
            assert match.state.statistics.snapshot().players.first.wins == 3

    asyncio.run(run())
