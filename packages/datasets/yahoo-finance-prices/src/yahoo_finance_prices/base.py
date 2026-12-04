"""The source injects its library client, exchange calendar and clock."""

from datetime import date, datetime
from typing import Protocol

from stock_close_actions.prices import PriceRequest
from yahoo_finance_prices.models import CalendarWindow, YahooResponse


class YahooClient(Protocol):
    def fetch(self, request: PriceRequest) -> YahooResponse: ...


class SessionCalendar(Protocol):
    def sessions(self, start: date, end: date) -> CalendarWindow: ...


class Clock(Protocol):
    def now(self) -> datetime: ...
