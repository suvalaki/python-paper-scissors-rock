"""A numeric pace entry and slider share one row without rewriting partial edits."""

from __future__ import annotations

from math import isfinite
from typing import TYPE_CHECKING, override

from textual import on
from textual.containers import Horizontal
from textual.message import Message
from textual.widgets import Input

from game_cli.tui.horizontal_slider import HorizontalSlider
from game_cli.tui.logarithmic_slider_range import LogarithmicSliderRange

if TYPE_CHECKING:
    from textual.app import ComposeResult


class PaceInput(Horizontal):
    DEFAULT_CSS = """
    PaceInput { height: 3; width: 1fr; }
    PaceInput > Input.pace-number { width: 9; margin-right: 1; }
    """

    class Changed(Message):
        """An intentional slider adjustment, suitable for immediate live playback."""

        def __init__(self, pace: PaceInput, seconds: float) -> None:
            super().__init__()
            self.pace, self.seconds = pace, seconds

        @property
        @override
        def control(self) -> PaceInput:
            return self.pace

    def __init__(self, seconds: float, *, input_id: str, id: str) -> None:
        super().__init__(id=id)
        self.initial_seconds = seconds
        self.number = Input(id=input_id, type="number", classes="pace-number")
        self.number.tooltip = (
            "Seconds between rounds. Enter a number; live entry uses Set pace."
        )
        self.slider = HorizontalSlider(
            LogarithmicSliderRange(), seconds, id=f"{input_id}-slider"
        )
        self.slider.tooltip = (
            "Logarithmic seconds: 0.01 left, 1 middle, 100 right. Equal distances multiply the delay. "
            "Left/Right adjusts; Home/End selects a limit. "
            "Exact numeric values stay intact, including 0; <0.01 or >100 marks an out-of-range thumb."
        )

    @override
    def compose(self) -> ComposeResult:
        self.number.value = str(self.initial_seconds)
        yield self.number
        yield self.slider

    @on(Input.Changed)
    def number_changed(self, event: Input.Changed) -> None:
        if event.input is not self.number or event.value != self.number.value:
            return
        try:
            value = float(event.value)
        except ValueError:
            return
        if isfinite(value) and value >= 0:
            self.slider.set_value(value)

    @on(HorizontalSlider.Selected)
    def slider_changed(self, event: HorizontalSlider.Selected) -> None:
        if event.slider is self.slider:
            event.stop()
            self.number.value = f"{event.value:g}"
            self.post_message(self.Changed(self, event.value))
