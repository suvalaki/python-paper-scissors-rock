"""Injected Yahoo responses use real exchange calendars without networking."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import override

import pytest
from dataset_tests.stock_support import AS_OF, FETCHED, INSTRUMENT

from stock_close_actions.prices import CloseBasis, PriceRequest
from yahoo_finance_prices.base import Clock, YahooClient
from yahoo_finance_prices.builder import YahooFinancePricesBuilder
from yahoo_finance_prices.calendar import ExchangeSessionCalendar
from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import YahooQuote, YahooResponse


@dataclass
class StubClient(YahooClient):
    response: YahooResponse
    calls: int = 0

    @override
    def fetch(self, request: PriceRequest) -> YahooResponse:
        self.calls += 1
        return self.response


class FixedClock(Clock):
    @override
    def now(self) -> datetime:
        return FETCHED


def request() -> PriceRequest:
    return PriceRequest(
        INSTRUMENT, date(2026, 11, 25), date(2026, 11, 30), 3, CloseBasis.RAW, AS_OF
    )


def response() -> YahooResponse:
    return YahooResponse(
        "TEST",
        "NYQ",
        "USD",
        "America/New_York",
        tuple(
            YahooQuote(day, Decimal(price))
            for day, price in (
                (date(2026, 11, 25), 100),
                (date(2026, 11, 27), 102),
                (date(2026, 11, 30), 102),
            )
        ),
    )


def test_exchange_holiday_early_close_and_availability_delay() -> None:
    client = StubClient(response())
    source = YahooFinancePricesBuilder(
        client, ExchangeSessionCalendar("XNYS"), FixedClock(), timedelta(hours=1)
    ).build()
    snapshot = source.load(request())
    assert snapshot.expected_sessions == (
        date(2026, 11, 25),
        date(2026, 11, 27),
        date(2026, 11, 30),
    )
    assert snapshot.closes[1].available_at == datetime(2026, 11, 27, 19, tzinfo=UTC)
    assert snapshot.source.calendar == "XNYS"
    assert snapshot.source.version and snapshot.source.calendar_version
    assert "assumed" in snapshot.source.availability_convention
    assert client.calls == 1


def test_incomplete_sessions_and_wrong_count_fail_before_download() -> None:
    client = StubClient(response())
    source = YahooFinancePricesBuilder(
        client, ExchangeSessionCalendar("XNYS"), FixedClock(), timedelta(0)
    ).build()
    with pytest.raises(YahooSourceError, match="incomplete"):
        source.load(replace(request(), as_of=datetime(2026, 11, 30, 20, tzinfo=UTC)))
    with pytest.raises(YahooSourceError, match="count"):
        source.load(replace(request(), close_count=4))
    with pytest.raises(YahooSourceError):
        source.load(replace(request(), start_session=date(2026, 11, 26), close_count=2))
    assert client.calls == 0


def test_source_rejects_schema_coverage_and_metadata_mismatches() -> None:
    correct = response()
    for changed in (
        replace(correct, symbol="OTHER"),
        replace(correct, currency="EUR"),
        replace(correct, exchange="NMS"),
        replace(correct, timezone="UTC"),
        replace(correct, quotes=correct.quotes[:-1]),
        replace(correct, quotes=tuple(reversed(correct.quotes))),
        replace(
            correct, quotes=(correct.quotes[0], correct.quotes[0], correct.quotes[2])
        ),
    ):
        source = YahooFinancePricesBuilder(
            StubClient(changed),
            ExchangeSessionCalendar("XNYS"),
            FixedClock(),
            timedelta(0),
        ).build()
        with pytest.raises(YahooSourceError):
            source.load(request())


def test_calendar_handles_dst_and_rejects_unknown_exchange() -> None:
    calendar = ExchangeSessionCalendar("XNYS")
    sessions = calendar.sessions(date(2026, 3, 6), date(2026, 3, 9)).sessions
    assert [day.closed_at.hour for day in sessions] == [21, 20]
    with pytest.raises(YahooSourceError, match="calendar"):
        ExchangeSessionCalendar("not-an-exchange").sessions(
            date(2026, 3, 6), date(2026, 3, 9)
        )


def test_unrepresentable_availability_fails_before_download() -> None:
    client = StubClient(response())
    source = YahooFinancePricesBuilder(
        client, ExchangeSessionCalendar("XNYS"), FixedClock(), timedelta.max
    ).build()
    with pytest.raises(YahooSourceError, match="datetime range"):
        source.load(request())
    assert client.calls == 0
    with pytest.raises(ValueError, match="nonnegative"):
        YahooFinancePricesBuilder(
            client, ExchangeSessionCalendar("XNYS"), FixedClock(), timedelta(seconds=-1)
        ).build()
