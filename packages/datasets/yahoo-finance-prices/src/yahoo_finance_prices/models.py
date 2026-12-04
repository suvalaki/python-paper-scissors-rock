"""Validated library-boundary quotes and calendar windows contain no DataFrames."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class YahooQuote:
    session: date
    close: Decimal


@dataclass(frozen=True, slots=True)
class YahooResponse:
    symbol: str
    exchange: str
    currency: str
    timezone: str
    quotes: tuple[YahooQuote, ...]


@dataclass(frozen=True, slots=True)
class TradingSession:
    session: date
    closed_at: datetime


@dataclass(frozen=True, slots=True)
class CalendarWindow:
    name: str
    version: str
    timezone: str
    sessions: tuple[TradingSession, ...]
