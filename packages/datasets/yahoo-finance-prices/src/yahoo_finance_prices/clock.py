"""Source retrieval time is separate from historical session availability."""

from datetime import UTC, datetime
from typing import override

from yahoo_finance_prices.base import Clock


class SystemClock(Clock):
    @override
    def now(self) -> datetime:
        return datetime.now(UTC)
