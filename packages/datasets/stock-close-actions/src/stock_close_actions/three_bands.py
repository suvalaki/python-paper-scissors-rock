"""Down < -d; same includes both -d and d; up > d."""

from decimal import Decimal

from stock_close_actions.bands import (
    BoundaryOwner,
    ClassifierIdentity,
    DirectionBand,
    Threshold,
)
from stock_close_actions.thresholds import OrderedThresholdClassifier
from stock_close_actions.validation import require_decimal


class ThreeBandClassifier(OrderedThresholdClassifier[DirectionBand]):
    __slots__ = ()

    def __init__(self, deadband: Decimal) -> None:
        require_decimal(deadband, "deadband")
        if deadband < 0:
            raise ValueError("deadband must be nonnegative")
        super().__init__(
            ClassifierIdentity(
                tuple(DirectionBand),
                (
                    Threshold(deadband.copy_negate(), BoundaryOwner.UPPER),
                    Threshold(deadband, BoundaryOwner.LOWER),
                ),
            )
        )
