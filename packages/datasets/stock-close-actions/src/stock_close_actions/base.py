"""Independent loaders, classification and mapping retain their declared types."""

from collections.abc import Hashable
from decimal import Decimal
from typing import Protocol

from game_engine.domain.choices import ChoiceCatalogue
from stock_close_actions.bands import ClassifierIdentity
from stock_close_actions.prices import PriceRequest, PriceSnapshot


class PriceSource(Protocol):
    def load(self, request: PriceRequest) -> PriceSnapshot: ...


class DeltaClassifier[BandT: Hashable](Protocol):
    @property
    def identity(self) -> ClassifierIdentity[BandT]: ...
    def classify(self, percentage: Decimal, /) -> BandT: ...


class ChoiceMapping[BandT: Hashable, ActionT: Hashable](Protocol):
    @property
    def bands(self) -> tuple[BandT, ...]: ...
    @property
    def catalogue(self) -> ChoiceCatalogue[ActionT]: ...
    @property
    def pairs(self) -> tuple[tuple[BandT, ActionT], ...]: ...
    def choice(self, band: BandT, /) -> ActionT: ...
