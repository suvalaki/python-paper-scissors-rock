"""Validate request coverage and completed sessions before publishing a snapshot."""

from dataclasses import dataclass
from datetime import timedelta
from importlib.metadata import version
from typing import override

from stock_close_actions.base import PriceSource
from stock_close_actions.prices import (
    DailyClose,
    PriceRequest,
    PriceSnapshot,
    PriceSourceIdentity,
)
from yahoo_finance_prices.base import Clock, SessionCalendar, YahooClient
from yahoo_finance_prices.source_validation import (
    require_response,
    session_availability,
)


@dataclass(frozen=True, slots=True)
class YahooFinancePriceSource(PriceSource):
    client: YahooClient
    calendar: SessionCalendar
    clock: Clock
    availability_delay: timedelta

    def __post_init__(self) -> None:
        if self.availability_delay < timedelta(0):
            raise ValueError("availability delay must be nonnegative")

    @override
    def load(self, request: PriceRequest) -> PriceSnapshot:
        window = self.calendar.sessions(request.start_session, request.end_session)
        expected = tuple(session.session for session in window.sessions)
        availability = session_availability(request, window, self.availability_delay)
        response = self.client.fetch(request)
        require_response(request, window, response)
        closes = tuple(
            DailyClose(quote.session, quote.close, time)
            for quote, time in zip(response.quotes, availability, strict=True)
        )
        identity = PriceSourceIdentity(
            "yfinance",
            version("yfinance"),
            window.name,
            window.version,
            f"exchange-close-plus-{self.availability_delay.total_seconds()}s-assumed",
        )
        return PriceSnapshot(request, expected, closes, identity, self.clock.now())
