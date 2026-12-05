"""Immutable market observations and date-precision news metadata."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class NewsItem:
    published_on: date
    title: str
    url: str
    publisher_zone: ZoneInfo

    @property
    def available_at(self) -> datetime:
        """First instant after the entire reported local publication day."""
        return datetime.combine(
            self.published_on + timedelta(days=1), time.min, self.publisher_zone
        )


@dataclass(frozen=True, slots=True)
class MarketSession:
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    news: tuple[NewsItem, ...] = ()

    def __post_init__(self) -> None:
        prices = (self.open, self.high, self.low, self.close)
        if not all(map(math.isfinite, prices)) or self.low <= 0:
            raise ValueError("OHLC prices must be finite and positive")
        if min(prices) != self.low or max(prices) != self.high or self.volume < 0:
            raise ValueError("Invalid OHLC range or share volume")
