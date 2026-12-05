"""The AAPL snapshot uses California publication dates and Nasdaq sessions."""

from dataclasses import dataclass
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

from daily_market_news.builder import DailyMarketNewsBuilder
from daily_market_news.models import NewsItem as DatedNewsItem

TICKER = "AAPL"
FIXTURES = Path(__file__).with_name("fixtures")
_PUBLISHER_ZONE = ZoneInfo("America/Los_Angeles")


@dataclass(frozen=True, slots=True)
class NewsItem(DatedNewsItem):
    publisher_zone: ZoneInfo = _PUBLISHER_ZONE


class AaplMarketNewsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AAPL_MARKET_NEWS_", frozen=True, extra="forbid"
    )
    prices: Path = FIXTURES / "aapl-prices.csv"
    announcements: Path = FIXTURES / "aapl-news.csv"

    def builder(self) -> DailyMarketNewsBuilder:
        return DailyMarketNewsBuilder(
            TICKER,
            self.prices,
            self.announcements,
            _PUBLISHER_ZONE,
            ZoneInfo("America/New_York"),
            time(9, 30),
            news_type=NewsItem,
        )
