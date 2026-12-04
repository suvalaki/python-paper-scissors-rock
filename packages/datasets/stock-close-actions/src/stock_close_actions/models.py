"""Derived one-sided actions retain their price and classification alignment."""

from collections.abc import Hashable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from game_engine.domain.validation import require_count
from stock_close_actions.prices import DailyClose
from stock_close_actions.validation import require_decimal


@dataclass(frozen=True, slots=True)
class ClosingAction[BandT: Hashable, ActionT: Hashable]:
    ordinal: int
    previous: DailyClose
    current: DailyClose
    percentage: Decimal
    band: BandT
    action: ActionT

    def __post_init__(self) -> None:
        require_count(self.ordinal, minimum=0, name="action ordinal")
        require_decimal(self.percentage, "percentage change")
        if self.previous.session >= self.current.session:
            raise ValueError(
                "closing action requires consecutive ordered source records"
            )

    @property
    def available_at(self) -> datetime:
        return max(self.previous.available_at, self.current.available_at)
