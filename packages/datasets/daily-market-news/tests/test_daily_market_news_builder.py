"""A publisher in another time zone can become available after the cutoff."""

from datetime import time
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from daily_market_news.builder import DailyMarketNewsBuilder


def test_local_midnight_after_exchange_cutoff_is_delayed(tmp_path: Path) -> None:
    prices = tmp_path / "prices.csv"
    prices.write_bytes(
        b"date,open,high,low,close,volume\n"
        b"2024-07-01,1,1,1,1,5\n2024-07-02,1,1,1,1,7\n2024-07-03,1,1,1,1,9\n"
    )
    announcements = tmp_path / "news.csv"
    announcements.write_bytes(
        b"published_on,title,url\n2024-07-01,Results released,https://example.org/1\n"
    )
    builder = DailyMarketNewsBuilder(
        "EXAMPLE",
        prices,
        announcements,
        ZoneInfo("America/Los_Angeles"),
        ZoneInfo("Asia/Tokyo"),
        time(9),
    )
    artifact = builder.build()
    first, second, third = artifact.history.snapshot()
    assert not first.news and not second.news
    assert [item.title for item in third.news] == ["Results released"]
    assert artifact.extent.record_count == 3
    assert (
        artifact.provenance.news_sha256
        == sha256(announcements.read_bytes()).hexdigest()
    )
    assert artifact.provenance.prices_sha256 == sha256(prices.read_bytes()).hexdigest()
