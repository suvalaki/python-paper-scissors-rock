"""Typed local prices; no external data service is called by dataset tests."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import override

from stock_close_actions.base import PriceSource
from stock_close_actions.prices import (
    CloseBasis,
    DailyClose,
    Instrument,
    PriceRequest,
    PriceSnapshot,
    PriceSourceIdentity,
)

SESSIONS = (
    date(2026, 11, 23),
    date(2026, 11, 24),
    date(2026, 11, 25),
    date(2026, 11, 27),
    date(2026, 11, 30),
    date(2026, 12, 1),
)
AS_OF = datetime(2026, 12, 2, tzinfo=UTC)
FETCHED = datetime(2026, 12, 3, tzinfo=UTC)
INSTRUMENT = Instrument("TEST", "NYQ", "USD")


def fixture_prices(values: tuple[Decimal, ...]) -> PriceSnapshot:
    sessions = SESSIONS[: len(values)]
    request = PriceRequest(
        INSTRUMENT, sessions[0], sessions[-1], len(values), CloseBasis.RAW, AS_OF
    )
    closes = tuple(
        DailyClose(
            session,
            value,
            datetime.combine(session, datetime.min.time(), UTC).replace(hour=22),
        )
        for session, value in zip(sessions, values, strict=True)
    )
    return PriceSnapshot(
        request,
        sessions,
        closes,
        PriceSourceIdentity("fixture", "1", "XNYS", "test", "fixture-published-times"),
        FETCHED,
    )


@dataclass
class FixturePriceSource(PriceSource):
    snapshot: PriceSnapshot
    calls: int = 0

    @override
    def load(self, request: PriceRequest) -> PriceSnapshot:
        self.calls += 1
        return self.snapshot
