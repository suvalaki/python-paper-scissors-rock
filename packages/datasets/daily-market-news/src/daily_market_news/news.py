"""Read source announcements and sort them by their first usable instant."""

import csv
from datetime import date
from io import StringIO
from zoneinfo import ZoneInfo

from daily_market_news.models import NewsItem
from dataset_support.limits import DatasetLimits


def read_news(
    source: bytes,
    publisher_zone: ZoneInfo,
    limits: DatasetLimits,
    record_type: type[NewsItem] = NewsItem,
) -> tuple[NewsItem, ...]:
    items: list[NewsItem] = []
    seen: set[str] = set()
    for row in csv.DictReader(StringIO(source.decode("utf-8-sig"), newline="")):
        limits.require(len(items) + 1)
        item = record_type(
            date.fromisoformat(row["published_on"]),
            row["title"],
            row["url"],
            publisher_zone,
        )
        if item.url in seen or not item.title.strip() or not item.url.strip():
            raise ValueError("Announcements require a title and unique source URL")
        items.append(item)
        seen.add(item.url)
    return tuple(sorted(items, key=lambda item: (item.available_at, item.url)))
