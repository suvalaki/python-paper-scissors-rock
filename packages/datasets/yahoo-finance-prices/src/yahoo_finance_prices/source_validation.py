"""Validate the calendar before download and source metadata before publication."""

from datetime import datetime, timedelta

from stock_close_actions.prices import PriceRequest
from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import CalendarWindow, YahooResponse


def session_availability(
    request: PriceRequest, window: CalendarWindow, delay: timedelta
) -> tuple[datetime, ...]:
    expected = tuple(session.session for session in window.sessions)
    if (
        len(expected) != request.close_count
        or not expected
        or expected[0] != request.start_session
        or expected[-1] != request.end_session
    ):
        raise YahooSourceError(
            "calendar range must exactly match requested sessions and count"
        )
    try:
        availability = tuple(session.closed_at + delay for session in window.sessions)
    except OverflowError as error:
        raise YahooSourceError(
            "availability delay exceeds the supported datetime range"
        ) from error
    if any(time > request.as_of for time in availability):
        raise YahooSourceError("requested range contains an incomplete trading session")
    return availability


def require_response(
    request: PriceRequest, window: CalendarWindow, response: YahooResponse
) -> None:
    if (
        response.symbol != request.instrument.symbol
        or response.exchange != request.instrument.exchange
        or response.currency != request.instrument.currency
        or response.timezone != window.timezone
    ):
        raise YahooSourceError(
            "Yahoo instrument metadata differs from requested symbol/exchange/currency/calendar"
        )
    if tuple(quote.session for quote in response.quotes) != tuple(
        session.session for session in window.sessions
    ):
        raise YahooSourceError(
            "Yahoo prices contain gaps, duplicates, disorder or unexpected sessions"
        )
