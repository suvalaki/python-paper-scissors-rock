"""Typed records and injected field transforms preserve source relationships."""

from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field as data_field
from datetime import date as Date
from typing import Protocol, override

from daily_market_news.models import NewsItem
from dataset_support.features import NumericField, TextField


class MarketRecord(Protocol):
    @property
    def date(self) -> Date: ...
    @property
    def open(self) -> float: ...
    @property
    def high(self) -> float: ...
    @property
    def low(self) -> float: ...
    @property
    def close(self) -> float: ...
    @property
    def volume(self) -> int: ...
    @property
    def news(self) -> tuple[NewsItem, ...]: ...


class NumericTransform[RecordT](Protocol):
    @property
    def field(self) -> NumericField: ...
    def value(self, previous: RecordT, current: RecordT) -> float | None: ...


class TextTransform[RecordT](Protocol):
    @property
    def field(self) -> TextField: ...
    def value(self, current: RecordT) -> tuple[str, ...]: ...


@dataclass(frozen=True, slots=True)
class NumericFunction[RecordT](NumericTransform[RecordT]):
    field: NumericField = data_field()
    function: Callable[[RecordT, RecordT], float | None]

    @override
    def value(self, previous: RecordT, current: RecordT) -> float | None:
        return self.function(previous, current)


@dataclass(frozen=True, slots=True)
class TextFunction[RecordT](TextTransform[RecordT]):
    field: TextField = data_field()
    function: Callable[[RecordT], tuple[str, ...]]

    @override
    def value(self, current: RecordT) -> tuple[str, ...]:
        return self.function(current)
