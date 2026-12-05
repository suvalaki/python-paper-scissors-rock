"""Pace positions cover four decades with one second exactly at the centre."""

import pytest

from game_cli.tui.logarithmic_slider_range import LogarithmicSliderRange


@pytest.mark.parametrize(
    "fraction,seconds", [(0, 0.01), (0.25, 0.1), (0.5, 1), (0.75, 10), (1, 100)]
)
def test_logarithmic_landmarks(fraction: float, seconds: float) -> None:
    scale = LogarithmicSliderRange()
    assert scale.at_fraction(fraction) == seconds
    assert scale.fraction(seconds) == pytest.approx(fraction)


def test_keyboard_adjustments_cross_one_second_with_equal_ratios() -> None:
    scale = LogarithmicSliderRange()
    assert 0.01 < scale.nudge(0.01, 1) < 0.02
    assert 0.8 < scale.nudge(1, -1) < 1
    assert 1 < scale.nudge(1, 1) < 1.2
    assert scale.nudge(0.01, -1) == 0.01
    assert scale.nudge(100, 1) == 100
    assert scale.at_fraction(-1) == 0.01 and scale.at_fraction(2) == 100


@pytest.mark.parametrize(
    "minimum,maximum", [(0, 100), (-1, 100), (1, 1), (2, 1), (0.01, float("inf"))]
)
def test_invalid_logarithmic_ranges(minimum: float, maximum: float) -> None:
    with pytest.raises(ValueError):
        LogarithmicSliderRange(minimum, maximum)
