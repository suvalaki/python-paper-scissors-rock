"""Finite ordered categories and exact ownership of threshold endpoints."""

from collections.abc import Hashable
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from stock_close_actions.validation import require_decimal


class BoundaryOwner(Enum):
    LOWER = "lower"
    UPPER = "upper"


@dataclass(frozen=True, slots=True)
class Threshold:
    value: Decimal
    boundary_owner: BoundaryOwner

    def __post_init__(self) -> None:
        require_decimal(self.value, "threshold")
        if not isinstance(self.boundary_owner, BoundaryOwner):
            raise ValueError("threshold requires explicit boundary ownership")


@dataclass(frozen=True, slots=True)
class ClassifierIdentity[BandT: Hashable]:
    bands: tuple[BandT, ...]
    thresholds: tuple[Threshold, ...]


class DirectionBand(Enum):
    DOWN = "down"
    SAME = "same"
    UP = "up"


class FiveBand(Enum):
    VERY_LOW = "very-low"
    LOW = "low"
    SAME = "same"
    HIGH = "high"
    VERY_HIGH = "very-high"
