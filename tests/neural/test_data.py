"""Regression tests for date-precision joins and historical data integrity."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

import pytest

from aapl_market_news.settings import AaplMarketNewsSettings
from daily_market_news.models import MarketSession

if TYPE_CHECKING:
    from pathlib import Path


def test_packaged_fixture() -> None:
    sessions = AaplMarketNewsSettings().builder().build().history.snapshot()
    assert len(sessions) == 506
    assert (sessions[0].date, sessions[-1].date) == (
        date(2015, 2, 17),
        date(2017, 2, 16),
    )
    assert sessions[0].close == 127.830002
    assert sessions[-1].volume == 22118000
    assert sum(bool(s.news) for s in sessions) == 69
    items = [item for session in sessions for item in session.news]
    assert len(items) == len({item.url for item in items}) == 102
    assert all(item.url.startswith("https://www.apple.com/newsroom/") for item in items)
    assert all(item.published_on < s.date for s in sessions for item in s.news)


def test_holiday_and_weekend_bulletins_reach_next_session(tmp_path: Path) -> None:
    prices = tmp_path / "prices.csv"
    prices.write_text(
        "date,open,high,low,close,volume\n2016-01-15,2,3,1,2,10\n"
        "2016-01-19,2,3,1,2,11\n2016-01-20,2,3,1,2,12\n",
        encoding="utf-8",
    )
    news = tmp_path / "news.csv"
    news.write_text(
        "published_on,title,url\n2016-01-19,Later,https://test.invalid/4\n"
        "2016-01-15,Friday,https://test.invalid/1\n"
        "2016-01-16,Weekend,https://test.invalid/2\n"
        "2016-01-18,Holiday,https://test.invalid/3\n",
        encoding="utf-8",
    )
    friday, tuesday, wednesday = (
        AaplMarketNewsSettings(prices=prices, announcements=news)
        .builder()
        .build()
        .history.snapshot()
    )
    assert not friday.news
    assert [item.title for item in tuesday.news] == ["Friday", "Weekend", "Holiday"]
    assert wednesday.news[0].title == "Later"
    assert tuesday.news[0].available_at == datetime(2016, 1, 16, 8, tzinfo=UTC)


def test_invalid_price_range_is_rejected() -> None:
    with pytest.raises(ValueError, match="range"):
        MarketSession(date(2016, 1, 15), 2, 3, 4, 2, 100)
