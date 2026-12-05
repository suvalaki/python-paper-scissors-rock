"""Named deterministic price features independent of a model or tensor layout."""

import math

from dataset_support.features import NumericField, TextField
from market_direction_examples.base import MarketRecord, NumericFunction, TextFunction


def open_return(previous: MarketRecord, current: MarketRecord) -> float:
    return math.log(current.open / previous.close) if previous is not current else 0.0


def intraday_return(previous: MarketRecord, current: MarketRecord) -> float:
    return math.log(current.close / current.open)


def price_range(previous: MarketRecord, current: MarketRecord) -> float:
    return math.log(current.high / current.low)


def close_return(previous: MarketRecord, current: MarketRecord) -> float:
    return math.log(current.close / previous.close)


def volume_change(previous: MarketRecord, current: MarketRecord) -> float:
    return math.log1p(current.volume) - math.log1p(previous.volume)


def elapsed_days(previous: MarketRecord, current: MarketRecord) -> float:
    return float((current.date - previous.date).days)


def headlines(current: MarketRecord) -> tuple[str, ...]:
    return tuple(item.title for item in current.news)


DEFAULT_NUMERIC: tuple[NumericFunction[MarketRecord], ...] = (
    NumericFunction(NumericField("open_return", "log ratio"), open_return),
    NumericFunction(NumericField("intraday_return", "log ratio"), intraday_return),
    NumericFunction(NumericField("price_range", "log ratio"), price_range),
    NumericFunction(NumericField("close_return", "log ratio"), close_return),
    NumericFunction(NumericField("volume_change", "log ratio"), volume_change),
    NumericFunction(NumericField("elapsed_days", "days"), elapsed_days),
)
DEFAULT_TEXT: tuple[TextFunction[MarketRecord], ...] = (
    TextFunction(TextField("headlines"), headlines),
)
