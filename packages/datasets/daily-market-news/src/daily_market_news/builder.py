"""Build one finite, reproducible sample for a ticker and exchange calendar."""

import csv
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, datetime, time
from hashlib import sha256
from io import StringIO
from pathlib import Path
from typing import override
from zoneinfo import ZoneInfo

from daily_market_news.models import MarketSession, NewsItem
from daily_market_news.news import read_news
from dataset_support.base import DatasetBuilder
from dataset_support.frozen_history import FrozenHistory
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import DatasetArtifact, HistoryExtent


@dataclass(frozen=True, slots=True)
class MarketDatasetProvenance:
    ticker: str
    publisher_zone: str
    exchange_zone: str
    news_cutoff: time
    prices_sha256: str
    news_sha256: str


@dataclass(frozen=True, slots=True)
class DailyMarketNewsBuilder(DatasetBuilder[MarketSession, MarketDatasetProvenance]):
    ticker: str
    prices: Path
    announcements: Path
    publisher_zone: ZoneInfo
    exchange_zone: ZoneInfo
    news_cutoff: time
    limits: DatasetLimits = DEFAULT_LIMITS
    news_type: type[NewsItem] = NewsItem

    @override
    def build(self) -> DatasetArtifact[MarketSession, MarketDatasetProvenance]:
        prices = self.prices.read_bytes()
        announcements = self.announcements.read_bytes()
        news = read_news(
            announcements, self.publisher_zone, self.limits, self.news_type
        )
        records = self._sessions(prices, news)
        provenance = MarketDatasetProvenance(
            self.ticker,
            self.publisher_zone.key,
            self.exchange_zone.key,
            self.news_cutoff,
            sha256(prices).hexdigest(),
            sha256(announcements).hexdigest(),
        )
        return DatasetArtifact(
            FrozenHistory(records),
            HistoryExtent(len(records), len(records)),
            provenance,
        )

    def _sessions(
        self, prices: bytes, news: tuple[NewsItem, ...]
    ) -> tuple[MarketSession, ...]:
        sessions: list[MarketSession] = []
        instants = tuple(item.available_at for item in news)
        start = 0
        for row in csv.DictReader(StringIO(prices.decode("utf-8-sig"), newline="")):
            self.limits.require(len(sessions) + 1)
            day = date.fromisoformat(row["date"])
            if sessions and day <= sessions[-1].date:
                raise ValueError("Bar dates must be strictly increasing")
            cutoff = datetime.combine(day, self.news_cutoff, self.exchange_zone)
            end = bisect_right(instants, cutoff, lo=start)
            sessions.append(
                MarketSession(
                    day,
                    float(row["open"]),
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                    int(row["volume"]),
                    news[start:end] if sessions else (),
                )
            )
            start = end
        if len(sessions) < 2:
            raise ValueError(
                "Need at least two price sessions for next-session forecasting"
            )
        return tuple(sessions)
