"""Typed shell fixtures exercise actual worker completion and widget input."""

from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest
from textual.pilot import Pilot

from game_cli.tui.shell.application import PolicyApplication
from game_cli.tui.shell.controls.action_button import ActionButton
from game_cli.tui.shell.match_screen import MatchScreen
from game_engine.duration.fixed import FixedRounds
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture

type Shell = PolicyApplication[Gesture, RpsPolicyEntry]


def shell(tmp_path: Path, rounds: int | None = None) -> Shell:
    service = RpsExperience(
        LibraryConfiguration(
            user_file=tmp_path / "policies.local.toml",
        )
    )
    initial = (
        service.named_match("fixed-rock", FixedRounds(rounds))
        if rounds is not None
        else None
    )
    app = PolicyApplication[Gesture, RpsPolicyEntry](service, initial=initial)
    # Test actual controls without racing a focus-scroll animation between clicks.
    app.animation_level = "none"
    return app


def match_screen(app: Shell) -> MatchScreen[Gesture]:
    assert isinstance(app.screen, MatchScreen)
    return cast("MatchScreen[Gesture]", app.screen)


async def click(pilot: Pilot[int], selector: str) -> bool:
    # Pilot captures coordinates before its own pause; settle the layout first.
    await pilot.pause()
    await pilot.wait_for_scheduled_animations()
    widget = pilot.app.screen.query_one(selector)
    landed = await pilot.click(
        widget, offset=(widget.region.width // 2, widget.region.height // 2)
    )
    assert landed, f"click did not reach {widget!r}"
    return landed


async def wait_for(pilot: Pilot[int], predicate: Callable[[], bool]) -> None:
    for _ in range(150):
        await pilot.pause(0.01)
        if predicate():
            return
    pytest.fail("application did not reach the expected state")


async def prompt(pilot: Pilot[int], match: MatchScreen[Gesture]) -> None:
    await wait_for(
        pilot, lambda: not match.choice.disabled or match.failure is not None
    )
    assert match.failure is None


async def finished(pilot: Pilot[int], match: MatchScreen[Gesture]) -> None:
    await wait_for(pilot, lambda: match.report is not None or match.failure is not None)
    assert match.failure is None
    await wait_for(pilot, match.thread_finished.is_set)
    await pilot.pause(0.06)


async def submit(pilot: Pilot[int], match: MatchScreen[Gesture], value: str) -> None:
    button = next(
        button
        for button in match.query(ActionButton)
        if button.control.submission == value
    )
    match.set_focus(button)
    await pilot.press("enter")
