"""A finite numeric scale keeps slider positioning and keyboard steps consistent."""

from dataclasses import dataclass, field
from math import isfinite
from typing import override

from game_cli.tui.slider_base import SliderScale


@dataclass(frozen=True, slots=True)
class FiniteSliderRange(SliderScale):
    minimum: float = field()
    maximum: float = field()
    step: float

    def __post_init__(self) -> None:
        values = (self.minimum, self.maximum, self.step)
        if any(isinstance(value, bool) or not isfinite(value) for value in values):
            raise ValueError("slider bounds and step must be finite numbers")
        if (
            not isfinite(self.width)
            or self.maximum <= self.minimum
            or not 0 < self.step <= self.width
        ):
            raise ValueError("slider needs increasing bounds and a positive step")

    @property
    def width(self) -> float:
        return self.maximum - self.minimum

    @override
    def clamp(self, value: float) -> float:
        if isinstance(value, bool) or not isfinite(value):
            raise ValueError("slider value must be finite")
        return min(self.maximum, max(self.minimum, value))

    @override
    def quantize(self, value: float) -> float:
        steps = round((self.clamp(value) - self.minimum) / self.step)
        return self.clamp(round(self.minimum + steps * self.step, 12))

    @override
    def at_fraction(self, fraction: float) -> float:
        return self.quantize(self.minimum + self.width * fraction)

    @override
    def fraction(self, value: float) -> float:
        return (self.clamp(value) - self.minimum) / self.width

    @override
    def nudge(self, value: float, steps: int) -> float:
        return self.quantize(value + steps * self.step)
