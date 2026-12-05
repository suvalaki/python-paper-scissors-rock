"""Keyboard, mouse and partial numeric edits share one explicit finite scale."""

import asyncio
from typing import override

import pytest
from textual import on
from textual.app import App, ComposeResult

from game_cli.tui.horizontal_slider import HorizontalSlider
from game_cli.tui.pace_input import PaceInput
from game_cli.tui.slider_range import FiniteSliderRange


class PaceHarness(App[None]):
    def __init__(self) -> None:
        super().__init__()
        self.pace = PaceInput(0.3, input_id="pace", id="test-pace")
        self.changes: list[float] = []

    @override
    def compose(self) -> ComposeResult:
        yield self.pace

    @on(PaceInput.Changed)
    def pace_changed(self, event: PaceInput.Changed) -> None:
        self.changes.append(event.seconds)


@pytest.mark.parametrize(
    ("minimum", "maximum", "step"),
    [(0, 0, 1), (1, 0, 1), (0, 1, 0), (0, 1, 2), (0, float("inf"), 1)],
)
def test_range_rejects_invalid_bounds(
    minimum: float, maximum: float, step: float
) -> None:
    with pytest.raises(ValueError):
        FiniteSliderRange(minimum, maximum, step)


def test_range_clamps_quantizes_and_rejects_nonfinite_values() -> None:
    scale = FiniteSliderRange(0, 60, 0.1)
    assert scale.at_fraction(-1) == 0
    assert scale.at_fraction(2) == 60
    assert scale.quantize(0.30000000000000004) == 0.3
    with pytest.raises(ValueError):
        scale.clamp(float("nan"))


@pytest.mark.parametrize("size", [(80, 24), (60, 20)])
def test_keyboard_changes_and_numbers_stay_on_one_row(size: tuple[int, int]) -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test(size=size) as pilot:
            slider = app.pace.slider
            slider.focus()
            await pilot.press("home", "right", "right", "left")
            assert slider.value == 0.011
            assert app.pace.number.value == "0.011"
            assert app.changes == [0.01, 0.011, 0.013, 0.011]
            await pilot.press("end", "right")
            assert slider.value == 100
            assert app.changes[-1] == 100
            assert len(app.changes) == 6
            assert app.pace.number.region.y + 1 == slider.region.y
            assert slider.region.right <= size[0]
            assert app.pace.region.height == 3
            slider.disabled = True
            await pilot.press("home")
            assert slider.value == 100

    asyncio.run(run())


@pytest.mark.parametrize(
    ("value", "invalid", "key"), [("0.01", "-", "home"), ("100", "", "end")]
)
def test_selecting_current_endpoint_repairs_invalid_number(
    value: str, invalid: str, key: str
) -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test() as pilot:
            app.pace.number.value = value
            await pilot.pause()
            app.pace.number.value = invalid
            await pilot.pause()
            assert app.changes == []
            app.pace.slider.focus()
            await pilot.press(key)
            assert app.pace.number.value == value
            assert app.changes == [float(value)]

    asyncio.run(run())


def test_mouse_click_drag_and_capture_release() -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test() as pilot:
            slider = app.pace.slider
            await pilot.click(slider, offset=(0, 0))
            assert slider.value == 0.01
            await pilot.mouse_down(slider, offset=(slider.track_width // 2, 0))
            assert app.mouse_captured is slider
            assert slider.value == 1
            await pilot.hover(slider, offset=(slider.track_width - 1, 0))
            await pilot.mouse_up(slider, offset=(slider.track_width - 1, 0))
            assert slider.value == 100
            assert app.pace.number.value == "100"
            assert app.mouse_captured is None
            assert isinstance(app.focused, HorizontalSlider)

    asyncio.run(run())


@pytest.mark.parametrize("source", ["0", "150"])
def test_out_of_range_numeric_label_does_not_move_the_centre_during_a_click(
    source: str,
) -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test(size=(60, 20)) as pilot:
            app.pace.number.value = source
            await pilot.pause()
            slider = app.pace.slider
            width = slider.track_width
            await pilot.click(slider, offset=(width // 2, 0))
            assert slider.track_width == width
            assert slider.value == 1 and app.pace.number.value == "1"

    asyncio.run(run())


def test_partial_numeric_edits_survive_silent_sync_and_recover() -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test() as pilot:
            number, slider = app.pace.number, app.pace.slider
            number.value = "2."
            await pilot.pause()
            assert number.value == "2." and slider.value == 2
            for invalid in ("", "-", "1e", "nan", "-1"):
                number.value = invalid
                await pilot.pause()
                assert number.value == invalid and slider.value == 2
            number.value = "1.25"
            await pilot.pause()
            assert slider.value == 1.25 and number.value == "1.25"
            assert app.changes == []
            number.value = "-"
            await pilot.pause()
            slider.focus()
            await pilot.press("home")
            assert number.value == "0.01" and app.changes == [0.01]

    asyncio.run(run())


def test_larger_numeric_value_is_preserved_and_slider_is_honest() -> None:
    async def run() -> None:
        app = PaceHarness()
        async with app.run_test() as pilot:
            app.pace.number.value = "150"
            await pilot.pause()
            assert app.pace.number.value == "150"
            assert app.pace.slider.value == 100
            assert app.pace.slider.range_label == ">100"
            assert app.changes == []
            app.pace.slider.focus()
            await pilot.press("end")
            assert app.pace.number.value == "100"
            assert app.pace.slider.range_label == "100"
            assert app.changes == [100]

    asyncio.run(run())
