"""Use the exchange calendar library for holidays, DST and early closes."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from importlib.metadata import version
from typing import override

import exchange_calendars

from yahoo_finance_prices.base import SessionCalendar
from yahoo_finance_prices.errors import YahooSourceError
from yahoo_finance_prices.models import CalendarWindow, TradingSession
from yahoo_finance_prices.values import objects


@dataclass(frozen=True, slots=True)
class ExchangeSessionCalendar(SessionCalendar):
    name: str

    @override
    def sessions(self, start: date, end: date) -> CalendarWindow:
        try:
            calendar = exchange_calendars.get_calendar(
                self.name, start=start.isoformat(), end=end.isoformat()
            )
            raw_labels: object = calendar.sessions_in_range(
                start.isoformat(), end.isoformat()
            ).tolist()
            labels = objects(raw_labels)
            sessions: list[TradingSession] = []
            for label in labels:
                if not isinstance(label, datetime):
                    raise YahooSourceError("calendar session labels must be dates")
                closed: object = calendar.session_close(label).to_pydatetime()
                if not isinstance(closed, datetime) or closed.tzinfo is None:
                    raise YahooSourceError("calendar close must be timezone-aware")
                sessions.append(TradingSession(label.date(), closed.astimezone(UTC)))
            return CalendarWindow(
                str(calendar.name),
                version("exchange-calendars"),
                str(calendar.tz),
                tuple(sessions),
            )
        except Exception as error:
            raise YahooSourceError(
                "invalid or unsupported exchange calendar range"
            ) from error
