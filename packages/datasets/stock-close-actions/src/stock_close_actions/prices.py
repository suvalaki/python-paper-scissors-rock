"""Daily source snapshots include exact sessions and explicit knowledge limits."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from game_engine.domain.validation import require_count
from stock_close_actions.snapshot_validation import (
    require_availability,
    require_extent,
    require_sessions,
)
from stock_close_actions.validation import require_decimal, require_utc


class CloseBasis(Enum):
    RAW = "raw"
    ADJUSTED = "adjusted"


class DataVintage(Enum):
    RETROSPECTIVE = "retrospective"


@dataclass(frozen=True, slots=True)
class Instrument:
    symbol: str
    exchange: str
    currency: str

    def __post_init__(self) -> None:
        if not all(
            isinstance(value, str) and value.strip() == value and value
            for value in (self.symbol, self.exchange, self.currency)
        ):
            raise ValueError(
                "instrument symbol/exchange/currency must be explicit nonblank identifiers"
            )


@dataclass(frozen=True, slots=True)
class PriceRequest:
    instrument: Instrument
    start_session: date
    end_session: date
    close_count: int
    basis: CloseBasis
    as_of: datetime

    def __post_init__(self) -> None:
        require_count(self.close_count, minimum=2, name="source closes")
        if type(self.start_session) is not date or type(self.end_session) is not date:
            raise ValueError("price range endpoints must be session dates")
        if self.start_session > self.end_session or self.end_session == date.max:
            raise ValueError("price session range is invalid")
        if not isinstance(self.basis, CloseBasis):
            raise ValueError("an explicit supported close basis is required")
        require_utc(self.as_of, "as_of")


@dataclass(frozen=True, slots=True)
class DailyClose:
    session: date
    value: Decimal
    available_at: datetime

    def __post_init__(self) -> None:
        if type(self.session) is not date:
            raise ValueError("daily close requires a session date")
        require_decimal(self.value, "close")
        if self.value <= 0:
            raise ValueError("close must be positive")
        require_utc(self.available_at, "price availability")


@dataclass(frozen=True, slots=True)
class PriceSourceIdentity:
    name: str
    version: str
    calendar: str
    calendar_version: str
    availability_convention: str

    def __post_init__(self) -> None:
        if not all(
            value.strip()
            for value in (
                self.name,
                self.version,
                self.calendar,
                self.calendar_version,
                self.availability_convention,
            )
        ):
            raise ValueError("price source identity fields must be nonblank")


@dataclass(frozen=True, slots=True)
class PriceSnapshot:
    request: PriceRequest
    expected_sessions: tuple[date, ...]
    closes: tuple[DailyClose, ...]
    source: PriceSourceIdentity
    fetched_at: datetime
    vintage: DataVintage = DataVintage.RETROSPECTIVE

    def __post_init__(self) -> None:
        if self.vintage is not DataVintage.RETROSPECTIVE:
            raise ValueError(
                "this source schema only supports qualified retrospective snapshots"
            )
        require_extent(self)
        require_sessions(self)
        require_availability(self)
