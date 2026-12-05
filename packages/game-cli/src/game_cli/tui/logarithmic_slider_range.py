"""Equal slider distances represent equal ratios of positive delays."""

from dataclasses import dataclass
from math import isfinite, log10
from typing import override

from game_cli.tui.slider_base import SliderScale


@dataclass(frozen=True, slots=True)
class LogarithmicSliderRange(SliderScale):
    minimum: float = 0.01
    maximum: float = 100
    steps_per_decade: int = 20

    def __post_init__(self) -> None:
        if any(
            isinstance(value, bool) or not isfinite(value)
            for value in (self.minimum, self.maximum)
        ):
            raise ValueError("logarithmic bounds must be finite numbers")
        if not 0 < self.minimum < self.maximum:
            raise ValueError("logarithmic bounds must be positive and increasing")
        if isinstance(self.steps_per_decade, bool) or self.steps_per_decade < 1:
            raise ValueError("logarithmic keyboard steps must be positive")

    @override
    def clamp(self, value: float) -> float:
        if isinstance(value, bool) or not isfinite(value):
            raise ValueError("slider value must be finite")
        return min(self.maximum, max(self.minimum, value))

    @override
    def fraction(self, value: float) -> float:
        return (log10(self.clamp(value)) - log10(self.minimum)) / (
            log10(self.maximum) - log10(self.minimum)
        )

    @override
    def quantize(self, value: float) -> float:
        exponent = (
            round(log10(self.clamp(value)) * self.steps_per_decade)
            / self.steps_per_decade
        )
        return self.clamp(float(f"{10**exponent:.2g}"))

    @override
    def at_fraction(self, fraction: float) -> float:
        if not isfinite(fraction):
            raise ValueError("slider position must be finite")
        fraction = min(1, max(0, fraction))
        exponent = log10(self.minimum) + fraction * (
            log10(self.maximum) - log10(self.minimum)
        )
        return self.quantize(10**exponent)

    @override
    def nudge(self, value: float, steps: int) -> float:
        exponent = log10(self.clamp(value)) + steps / self.steps_per_decade
        exponent = min(log10(self.maximum), max(log10(self.minimum), exponent))
        return self.quantize(10**exponent)
