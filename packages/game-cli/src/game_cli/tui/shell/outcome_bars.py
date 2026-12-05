"""Responsive outcome bars share exact P1/draw/P2 labels and honest empty states."""

from collections.abc import Hashable
from dataclasses import dataclass
from math import floor
from typing import override

from rich.console import Console, ConsoleOptions, RenderResult
from rich.style import Style
from rich.text import Text
from textual.widgets import Static

from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.statistics.trends import (
    EmptyOutcomeTrend,
    OutcomeBarModel,
    OutcomeShares,
    UnavailableOutcomeTrend,
)
from game_cli.tui.base import TuiView

_BACKGROUND = "#0b1220"
_FOREGROUND = "#e2e8f0"
_COLORS = ("#4ade80", "#facc15", "#fb7185")
_NAMES = ("P1 win", "Draw", "P2 win")


def _text(value: str, color: str = _FOREGROUND) -> Text:
    return Text(value, style=Style(color=color, bgcolor=_BACKGROUND), overflow="fold")


def _values(shares: OutcomeShares) -> tuple[float, float, float]:
    return shares.first_win, shares.draw, shares.second_win


def _bar(shares: OutcomeShares, width: int) -> Text:
    values = _values(shares)
    exact = tuple(value * width for value in values)
    cells = [floor(value) for value in exact]
    missing = width - sum(cells)
    remainder = sorted(
        range(3), key=lambda index: exact[index] - cells[index], reverse=True
    )
    for index in remainder[:missing]:
        cells[index] += 1
    text = _text("")
    for count, color in zip(cells, _COLORS, strict=True):
        text.append("█" * count, style=Style(color=color, bgcolor=color))
    return text


def _legend(shares: OutcomeShares, width: int) -> tuple[Text, ...]:
    values = _values(shares)
    if width < 20:
        return tuple(
            _text(f"{name}: {value:.1%}", color)
            for name, value, color in zip(_NAMES, values, _COLORS, strict=True)
        )
    column = (width - 2) // 3
    names, percentages = _text(""), _text("")
    for index, (name, value, color) in enumerate(
        zip(_NAMES, values, _COLORS, strict=True)
    ):
        if index:
            names.append(" ")
            percentages.append(" ")
        names.append(name.center(column), style=Style(color=color, bgcolor=_BACKGROUND))
        percentages.append(
            f"{value:.1%}".center(column), style=Style(color=color, bgcolor=_BACKGROUND)
        )
    return names, percentages


def _all_time[ActionT: Hashable](
    statistics: SessionStatistics[ActionT],
) -> OutcomeShares:
    first, second = statistics.players.first, statistics.players.second
    rounds = statistics.completed_rounds
    if (
        first.draws != second.draws
        or first.losses != second.wins
        or second.losses != first.wins
        or first.wins + first.draws + second.wins != rounds
    ):
        raise ValueError("statistics do not describe complementary completed outcomes")
    return OutcomeShares(
        first.wins / rounds, first.draws / rounds, second.wins / rounds
    )


@dataclass(frozen=True, slots=True)
class _OutcomeBars[ActionT: Hashable]:
    model: OutcomeBarModel[ActionT]

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        width = max(1, options.max_width)
        statistics, trend = self.model.statistics, self.model.trend
        if isinstance(statistics, StatisticsUnavailable):
            yield _text("Outcome shares unavailable")
            yield _text(statistics.reason)
            yield _text(f"EMA span {trend.span} | alpha=2/{trend.span + 1}")
            yield _text("Unavailable")
            return
        yield _text(f"All-time (n={statistics.completed_rounds})")
        if statistics.completed_rounds == 0:
            yield _text("No completed rounds yet")
        else:
            try:
                shares = _all_time(statistics)
            except ValueError as error:
                yield _text(f"Unavailable: {error}")
            else:
                yield _bar(shares, width)
                yield from _legend(shares, width)
        yield _text(f"EMA span {trend.span} | alpha=2/{trend.span + 1}")
        if isinstance(trend, EmptyOutcomeTrend):
            yield _text("No outcome samples yet")
        elif isinstance(trend, UnavailableOutcomeTrend):
            yield _text(f"EMA unavailable: {trend.reason}")
        else:
            yield _bar(trend.shares, width)
            yield from _legend(trend.shares, width)


class OutcomeBarsView[ActionT: Hashable](TuiView[OutcomeBarModel[ActionT], Static]):
    def __init__(self) -> None:
        self._widget = Static("", id="outcome-bars", markup=False)
        self._widget.styles.height = "auto"

    @property
    @override
    def widget(self) -> Static:
        return self._widget

    @override
    def present(self, model: OutcomeBarModel[ActionT], /) -> None:
        self._widget.update(_OutcomeBars(model))
