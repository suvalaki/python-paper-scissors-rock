"""Normalize aware daily labels to the declared exchange timezone."""

from datetime import datetime, time
from zoneinfo import ZoneInfo

from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import YahooQuote
from yahoo_finance_prices.values import decimal_close, objects


def decode_quote(
    timestamp: object, row: object, column: int, width: int, zone: ZoneInfo
) -> YahooQuote:
    values = objects(row)
    if (
        not isinstance(timestamp, datetime)
        or timestamp.tzinfo is None
        or len(values) != width
    ):
        raise YahooSourceError(
            "Yahoo rows need aware session timestamps and consistent columns"
        )
    local = timestamp.astimezone(zone)
    if local.time() != time(0):
        raise YahooSourceError(
            "daily Yahoo labels must identify local session midnight"
        )
    return YahooQuote(local.date(), decimal_close(values[column]))
