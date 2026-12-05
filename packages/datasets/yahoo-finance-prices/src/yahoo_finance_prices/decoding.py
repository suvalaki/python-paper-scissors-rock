"""Validate a foreign table before returning structured quotes."""

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import YahooQuote, YahooResponse
from yahoo_finance_prices.quote_decoding import decode_quote
from yahoo_finance_prices.values import is_mapping, objects, text


def decode_response(table: object, metadata: object, column: str) -> YahooResponse:
    if (
        not is_mapping(table)
        or set(table) != {"index", "columns", "data"}
        or not is_mapping(metadata)
    ):
        raise YahooSourceError("invalid Yahoo response schema")
    try:
        zone = ZoneInfo(text(metadata["exchangeTimezoneName"]))
        quotes = decode_quotes(table, column, zone)
        return YahooResponse(
            text(metadata["symbol"]),
            text(metadata["exchangeName"]),
            text(metadata["currency"]),
            text(metadata["exchangeTimezoneName"]),
            quotes,
        )
    except (KeyError, ZoneInfoNotFoundError) as error:
        raise YahooSourceError("Yahoo response lacks instrument metadata") from error


def decode_quotes(
    table: dict[str, object], column: str, zone: ZoneInfo
) -> tuple[YahooQuote, ...]:
    columns = tuple(text(value) for value in objects(table["columns"]))
    if len(set(columns)) != len(columns) or column not in columns:
        raise YahooSourceError("Yahoo response lacks a unique requested close column")
    index, rows = objects(table["index"]), objects(table["data"])
    if not index or len(index) != len(rows):
        raise YahooSourceError("Yahoo returned an empty or inconsistent price table")
    return tuple(
        decode_quote(timestamp, row, columns.index(column), len(columns), zone)
        for timestamp, row in zip(index, rows, strict=True)
    )
