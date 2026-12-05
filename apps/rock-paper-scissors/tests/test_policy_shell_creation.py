"""Actual widgets construct fixed and adaptive recipes and invalidate stale previews."""

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

from shell_tests.support import (
    click,
    finished,
    match_screen,
    prompt,
    shell,
    submit,
    wait_for,
)
from textual.containers import VerticalScroll
from textual.widgets import Button, Checkbox, Input, Select, TextArea

from game_cli.tui.shell.create_policy import CreatePolicyScreen
from game_cli.tui.shell.library import LibraryScreen
from game_cli.tui.shell.setup import SetupScreen

if TYPE_CHECKING:
    from rock_paper_scissors.library.schemas import RpsPolicyEntry
    from rps_game_definition.game import Gesture


def test_fixed_selector_save_reload_and_actual_gameplay(tmp_path: Path) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(100, 35)) as pilot:
            await click(pilot, "#policies")
            assert isinstance(app.screen, LibraryScreen)
            count = app.screen.table.row_count
            await click(pilot, "#new-policy")
            assert isinstance(app.screen, CreatePolicyScreen)
            screen: CreatePolicyScreen[Gesture, RpsPolicyEntry] = app.screen
            screen.query_one("#create-id", Input).value = "my-scissors"
            screen.query_one("#create-label", Input).value = "My scissors"
            screen.query_one("#create-fixed-choice", Select).value = "scissors"
            await pilot.pause()
            await click(pilot, "#preview-policy")
            assert screen.preview is not None
            assert not app.service.import_target.exists()
            assert "choice: scissors" in str(screen.preview_view.content)
            await click(pilot, "#save-policy")
            assert app.service.import_target.exists()
            await click(pilot, "#back")
            assert isinstance(app.screen, LibraryScreen)
            assert app.screen.table.row_count == count + 1
            app.open_setup("my-scissors")
            await pilot.pause()
            assert isinstance(app.screen, SetupScreen)
            app.screen.query_one("#until-exit", Checkbox).value = False
            app.screen.query_one("#rounds", Input).value = "1"
            await click(pilot, "#play-selected")
            match = match_screen(app)
            await prompt(pilot, match)
            await submit(pilot, match, "rock")
            await finished(pilot, match)
            assert match.state.statistics.snapshot().players.first.wins == 1

    asyncio.run(run())


def test_sarsa_form_lookback_validation_and_preview_invalidation(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(80, 24)) as pilot:
            await click(pilot, "#new-policy")
            assert isinstance(app.screen, CreatePolicyScreen)
            screen: CreatePolicyScreen[Gesture, RpsPolicyEntry] = app.screen
            screen.query_one("#policy-type", Select).value = "sarsa"
            screen.query_one("#create-id", Input).value = "my-sarsa"
            screen.query_one("#create-label", Input).value = "My SARSA"
            screen.query_one("#create-sarsa-history", Input).value = "100"
            screen.query_one("#create-sarsa-seed", Input).focus()
            await pilot.pause()
            await click(pilot, "#preview-policy")
            await pilot.pause()
            assert screen.preview is None
            assert screen.query_one("#save-policy", Button).disabled
            body = screen.query_one("#create-body", VerticalScroll).content_region
            await wait_for(pilot, lambda: screen.message.region.bottom <= body.bottom)
            assert body.y <= screen.message.region.y < body.bottom
            if screen.message.region.height <= body.height:
                assert screen.message.region.bottom <= body.bottom
            screen.query_one("#create-sarsa-history", Input).value = "2"
            screen.query_one("#create-sarsa-seed", Input).focus()
            await pilot.pause()
            await click(pilot, "#preview-policy")
            await pilot.pause()
            assert screen.preview is not None
            await wait_for(
                pilot, lambda: body.y <= screen.preview_view.region.y < body.bottom
            )
            assert body.y <= screen.preview_view.region.y < body.bottom
            assert "history: 2" in str(screen.preview_view.content)
            screen.query_one("#create-sarsa-history", Input).value = "100"
            screen.query_one("#create-sarsa-seed", Input).focus()
            await pilot.pause()
            await click(pilot, "#preview-policy")
            await pilot.pause()
            assert screen.preview is None
            await wait_for(pilot, lambda: screen.message.region.bottom <= body.bottom)
            assert screen.message.region.bottom <= body.bottom
            screen.query_one("#create-sarsa-history", Input).value = "2"
            await pilot.pause()
            await click(pilot, "#preview-policy")
            screen.query_one("#create-notes", TextArea).text = "My experiment"
            await pilot.pause()
            assert screen.preview is None
            assert screen.query_one("#save-policy", Button).disabled
            await click(pilot, "#preview-policy")
            await click(pilot, "#save-policy")
            assert "history: 2" in app.service.show_policy("my-sarsa")
            assert "My experiment" in app.service.show_policy("my-sarsa")
            assert screen.query_one("#save-policy", Button).disabled

    asyncio.run(run())


def test_all_policy_types_have_forms_and_type_changes_invalidate_preview(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(100, 35)) as pilot:
            app.open_create_policy()
            await pilot.pause()
            assert isinstance(app.screen, CreatePolicyScreen)
            screen: CreatePolicyScreen[Gesture, RpsPolicyEntry] = app.screen
            for template in screen.templates:
                screen.query_one("#policy-type", Select).value = template.id
                await pilot.pause()
                assert screen.selected == template.id
                assert screen.forms[template.id].display
                assert len(screen.forms[template.id].controls) == len(
                    template.parameters
                )
                assert template.description in str(screen.explanation.content)
            screen.query_one("#policy-type", Select).value = "mirror-last"
            screen.query_one("#create-id", Input).value = "my-mirror"
            screen.query_one("#create-label", Input).value = "My mirror"
            await pilot.pause()
            await click(pilot, "#preview-policy")
            assert screen.preview is not None
            screen.query_one("#policy-type", Select).value = "fixed"
            await pilot.pause()
            assert screen.preview is None
            assert screen.query_one("#save-policy", Button).disabled

    asyncio.run(run())
