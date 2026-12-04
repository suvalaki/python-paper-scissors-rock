"""Declared threshold data determines classification for any finite band set."""

from collections.abc import Hashable
from dataclasses import dataclass
from decimal import Decimal
from itertools import pairwise
from typing import override

from stock_close_actions.bands import BoundaryOwner, ClassifierIdentity, Threshold
from stock_close_actions.base import DeltaClassifier
from stock_close_actions.validation import require_decimal, require_identities


def require_adjacent_thresholds(previous: Threshold, current: Threshold) -> None:
    if previous.value > current.value:
        raise ValueError("thresholds must be ordered")
    if previous.value == current.value and (
        previous.boundary_owner is not BoundaryOwner.UPPER
        or current.boundary_owner is not BoundaryOwner.LOWER
    ):
        raise ValueError("equal thresholds must delimit a single inclusive point band")


@dataclass(frozen=True, slots=True)
class OrderedThresholdClassifier[BandT: Hashable](DeltaClassifier[BandT]):
    definition: ClassifierIdentity[BandT]

    def __post_init__(self) -> None:
        bands, cuts = self.definition.bands, self.definition.thresholds
        require_identities(bands, "classifier bands")
        if not isinstance(cuts, tuple) or len(cuts) != len(bands) - 1:
            raise ValueError("classifier requires one fewer thresholds than bands")
        for previous, current in pairwise(cuts):
            require_adjacent_thresholds(previous, current)

    @property
    @override
    def identity(self) -> ClassifierIdentity[BandT]:
        return self.definition

    @override
    def classify(self, percentage: Decimal, /) -> BandT:
        require_decimal(percentage, "percentage change")
        for index, threshold in enumerate(self.definition.thresholds):
            if percentage < threshold.value or (
                percentage == threshold.value
                and threshold.boundary_owner is BoundaryOwner.LOWER
            ):
                return self.definition.bands[index]
        return self.definition.bands[-1]
