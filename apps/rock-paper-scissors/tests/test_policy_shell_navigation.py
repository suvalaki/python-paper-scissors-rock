"""Home, query and setup views drive actual matches through one shared service."""

import asyncio
from pathlib import Path

from shell_tests.support import click, finished, match_screen, prompt, shell, submit
from textual.containers import Horizontal
from textual.widgets import Checkbox, DataTable, Input, Static

from game_cli.experience.models import PolicyIdentity
from game_cli.tui.shell.details import PolicyDetailsScreen
from game_cli.tui.shell.home import HomeScreen
from game_cli.tui.shell.instructions import InstructionsScreen
from game_cli.tui.shell.library import LibraryScreen
from game_cli.tui.shell.setup import SetupScreen
from game_engine.domain.outcomes import CompletedSession


def test_home_rules_library_details_and_named_match(tmp_path: Path) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            assert isinstance(app.screen, HomeScreen)
            await click(pilot, "#how-to-play")
            assert isinstance(app.screen, InstructionsScreen)
            assert "Paper beats rock" in str(app.screen.view.widget.content)
            assert "ONE shortcut" in str(app.screen.view.widget.content)
            assert "Do not type full move names" in str(app.screen.view.widget.content)
            assert "--forever" not in str(app.screen.view.widget.content)
            assert "Enter a listed action name or number" in app.service.instructions()
            await click(pilot, "#back")
            await click(pilot, "#policies")
            assert isinstance(app.screen, LibraryScreen)
            table = app.screen.query_one(DataTable)
            assert table.row_count == len(app.service.library.entries)
            table.move_cursor(row=0)
            table.focus()
            await pilot.press("enter")
            assert isinstance(app.screen, PolicyDetailsScreen)
            assert "fixed-rock" in str(app.screen.view.widget.content)
            await click(pilot, "#play-policy")
            assert isinstance(app.screen, SetupScreen)
            app.screen.query_one("#until-exit", Checkbox).value = False
            app.screen.query_one("#rounds", Input).value = "1"
            await click(pilot, "#play-selected")
            match = match_screen(app)
            await prompt(pilot, match)
            await submit(pilot, match, "paper")
            await finished(pilot, match)
            assert match.report is not None
            assert isinstance(match.report.outcome, CompletedSession)
            assert match.state.statistics.snapshot().players.first.wins == 1
            assert "Always rock" in str(
                match.query_one("#match-information", Static).content
            )
            assert not match.query_one("#match-controls", Horizontal).display
            assert not match.query_one("#pace-controls", Horizontal).display
            message = str(match.message.content)
            match.resume()
            match.pause()
            match.step()
            assert str(match.message.content) == message
            await click(pilot, "#back-home")
            assert isinstance(app.screen, HomeScreen)
        assert match.thread_finished.is_set()

    asyncio.run(run())


def test_setup_random_opponent_is_the_seeded_library_selection(tmp_path: Path) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        expected = app.service.library.select_random(seed=17).id
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#play")
            assert isinstance(app.screen, SetupScreen)
            app.screen.query_one("#until-exit", Checkbox).value = False
            app.screen.query_one("#rounds", Input).value = "1"
            app.screen.query_one("#seed", Input).value = "17"
            await click(pilot, "#random-opponent")
            match = match_screen(app)
            await prompt(pilot, match)
            identity = match.match.information.participants.second
            assert isinstance(identity, PolicyIdentity) and identity.id == expected
            await submit(pilot, match, "rock")
            await finished(pilot, match)
            assert match.state.statistics.snapshot().completed_rounds == 1

    asyncio.run(run())


def test_setup_validation_keeps_the_form_available(tmp_path: Path) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#play")
            assert isinstance(app.screen, SetupScreen)
            app.screen.query_one("#until-exit", Checkbox).value = False
            app.screen.query_one("#rounds", Input).value = "0"
            await click(pilot, "#play-selected")
            assert isinstance(app.screen, SetupScreen)
            assert "Cannot start" in str(app.screen.message.content)
            app.screen.query_one("#rounds", Input).value = "1"
            app.screen.query_one("#until-exit", Checkbox).value = False
            await click(pilot, "#back")
            assert isinstance(app.screen, HomeScreen)

    asyncio.run(run())


def test_quick_play_chooses_an_eligible_opponent_and_never_stops_at_a_round_limit(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("g")
            match = match_screen(app)
            assert match.match.information.duration == "Until exit"
            identity = match.match.information.participants.second
            assert isinstance(identity, PolicyIdentity)
            assert identity.id in {entry.id for entry in app.service.library.entries}
            for _ in range(5):
                await prompt(pilot, match)
                await submit(pilot, match, "rock")
            await prompt(pilot, match)
            assert match.report is None
            assert match.state.statistics.snapshot().completed_rounds == 5
            assert match.match.information.participants.second is identity
            await pilot.press("escape")
            await finished(pilot, match)
            assert match.report is not None
            assert match.report.outcome.progress.completed_rounds == 5

    asyncio.run(run())
