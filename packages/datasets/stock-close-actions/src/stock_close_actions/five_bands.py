"""Five bands retain explicit inclusive outer shoulders and neutral endpoints."""

from decimal import Decimal

from stock_close_actions.bands import (
    BoundaryOwner,
    ClassifierIdentity,
    FiveBand,
    Threshold,
)
from stock_close_actions.thresholds import OrderedThresholdClassifier
from stock_close_actions.validation import require_decimal


class FiveBandClassifier(OrderedThresholdClassifier[FiveBand]):
    __slots__ = ()

    def __init__(self, deadband: Decimal, outer: Decimal) -> None:
        require_decimal(deadband, "deadband")
        require_decimal(outer, "outer threshold")
        if deadband < 0 or outer <= deadband:
            raise ValueError("five bands require outer > deadband >= 0")
        cuts = (
            Threshold(outer.copy_negate(), BoundaryOwner.UPPER),
            Threshold(deadband.copy_negate(), BoundaryOwner.UPPER),
            Threshold(deadband, BoundaryOwner.LOWER),
            Threshold(outer, BoundaryOwner.LOWER),
        )
        super().__init__(ClassifierIdentity(tuple(FiveBand), cuts))
