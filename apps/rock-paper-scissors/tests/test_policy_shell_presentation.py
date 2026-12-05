"""Completed rounds stay aligned and visible without losing input focus."""

import asyncio
from dataclasses import replace
from io import StringIO
from pathlib import Path

import pytest
from rich.console import Console
from rich.text import Text
from shell_tests.support import finished, match_screen, prompt, shell, wait_for
from textual.widgets import Button, Checkbox, Input, Label, OptionList

from game_cli.statistics.trends import ObservedOutcomeTrend
from game_cli.tui.shell.play_setup import PlaySetupScreen
from game_cli.tui.shell.policy_option import policy_option
from game_cli.tui.shell.policy_picker import PolicyPicker
from game_cli.tui.shell.policy_picker_screen import PolicyPickerScreen
from game_cli.tui.shell.watch_setup import WatchSetupScreen
from game_engine.duration.fixed import FixedRounds


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_duration_controls_share_a_row_and_disabled_rounds_are_muted(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=size) as pilot:
            for key in ("p", "w"):
                await pilot.press(key)
                assert isinstance(app.screen, (PlaySetupScreen, WatchSetupScreen))
                count = app.screen.query_one("#rounds", Input)
                label = app.screen.query_one("#rounds-label", Label)
                continuous = app.screen.query_one("#until-exit", Checkbox)
                assert count.region.y == continuous.region.y
                assert label.region.y == count.region.y + 1
                assert count.region.right <= continuous.region.x
                assert continuous.value
                assert count.disabled and label.disabled
                assert count.styles.opacity < 1
                continuous.focus()
                await pilot.press("space")
                await pilot.pause()
                assert not count.disabled and not label.disabled
                count.value = "7"
                await pilot.press("space")
                await pilot.pause()
                assert count.disabled and label.disabled
                assert count.styles.opacity < 1
                await pilot.press("space")
                await pilot.pause()
                assert not count.disabled and not label.disabled
                assert count.value == "7"
                assert count.styles.opacity == 1
                await pilot.press("escape")

    asyncio.run(run())


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_history_follows_new_rows_and_remains_a_table_when_finished(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path, rounds=20)
        async with app.run_test(size=size) as pilot:
            match = match_screen(app)
            for index in range(20):
                await prompt(pilot, match)
                assert isinstance(match.focused, Button)
                await pilot.press("p")
                await wait_for(
                    pilot,
                    lambda expected=index + 1: (
                        match.state.statistics.snapshot().completed_rounds == expected
                    ),
                )
            await finished(pilot, match)
            table = match.history
            await wait_for(pilot, lambda: table.scroll_y == table.max_scroll_y)
            assert table.max_scroll_y > 0
            assert table.row_count == 20
            assert [str(cell).strip() for cell in table.get_row_at(19)] == [
                "20",
                "paper",
                "rock",
                "Win",
            ]
            assert [column.label.plain.strip() for column in table.ordered_columns] == [
                "Round",
                "You",
                "Them",
                "Result",
            ]
            assert match.query_one("#match-body").display
            assert match.state.statistics.snapshot().players.first.wins == 20
            trend = match.state.trends.snapshot()
            assert isinstance(trend, ObservedOutcomeTrend)
            assert trend.samples == 20 and trend.shares.first_win == 1
            assert match.outcome_bars.widget.is_mounted
            assert not match.choice.display

    asyncio.run(run())


def test_policy_picker_rows_include_literal_wrapped_descriptions(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("w")
            assert isinstance(app.screen, WatchSetupScreen)
            picker = app.screen.query_one("#second-policy", PolicyPicker)
            await pilot.click(picker)
            await pilot.pause()
            assert picker.expanded
            assert isinstance(app.screen, PolicyPickerScreen)
            option = app.screen.query_one(OptionList).get_option_at_index(0)
            console = Console(width=72, file=StringIO(), record=True)
            console.print(option.prompt)
            rendered = console.export_text()
            assert "fixed-rock" in rendered and "predictable" in rendered
            assert len(rendered.splitlines()) > 1
            selected = picker.value
            await pilot.press("down", "escape")
            assert picker.value == selected
            await pilot.click(picker)
            await pilot.press("down", "enter")
            assert isinstance(picker.value, str)
            assert app.service.library.entry(picker.value).description
            assert not picker.expanded
            await pilot.press("escape")

    asyncio.run(run())


def test_policy_descriptions_do_not_interpret_user_markup(tmp_path: Path) -> None:
    entry = replace(
        shell(tmp_path).service.library.entries[0],
        label="[red]My policy[/red]",
        description="Keep [bold]these brackets[/bold] visible and wrap this explanation.",
    )
    console = Console(width=120, file=StringIO(), record=True)
    console.print(policy_option(entry))
    text = " ".join(console.export_text().split())
    assert "[red]My policy[/red]" in text
    assert "[bold]these brackets[/bold]" in text


def test_chart_tooltip_keeps_saved_policy_labels_literal(tmp_path: Path) -> None:
    (tmp_path / "policies.local.toml").write_text(
        'schema_version = 1\n[[policies]]\nid = "bracket-label"\n'
        'label = "[/bold]"\n[policies.configuration]\nkind = "fixed"\nchoice = "rock"\n',
        encoding="utf-8",
    )

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(80, 24)) as pilot:
            app.start_match(
                app.service.named_match("bracket-label", FixedRounds(1), None)
            )
            match = match_screen(app)
            await prompt(pilot, match)
            tooltip = match.outcome_bars.widget.tooltip
            assert isinstance(tooltip, Text)
            assert tooltip.plain == "P1: You\nP2: [/bold]"
            await pilot.press("escape")
            await finished(pilot, match)

    asyncio.run(run())


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_live_watch_has_visible_rounds_and_scores_in_compact_windows(
    tmp_path: Path, size: tuple[int, int]
) -> None:
    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=size) as pilot:
            await pilot.press("w")
            assert isinstance(app.screen, WatchSetupScreen)
            app.screen.query_one("#pace", Input).value = "60"
            app.screen.query_one("#until-exit", Checkbox).value = True
            await pilot.press("f5")
            match = match_screen(app)
            await wait_for(
                pilot, lambda: match.state.statistics.snapshot().completed_rounds == 1
            )
            await pilot.press("space")
            await pilot.pause()
            assert match.history.content_size.height >= 2
            assert match.query_one("#statistics-panel").content_region.height >= 5
            assert match.history.get_row_at(0)[-1].plain.strip() == "P2 win"
            await pilot.press("escape")
            await finished(pilot, match)

    asyncio.run(run())
