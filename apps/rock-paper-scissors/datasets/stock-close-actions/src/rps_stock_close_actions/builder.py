"""The concrete game binds three price bands without owning source algorithms."""

from dataclasses import dataclass
from decimal import Decimal
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.models import DatasetArtifact
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from stock_close_actions.bands import DirectionBand
from stock_close_actions.base import PriceSource
from stock_close_actions.mapping import BijectiveChoiceMapping
from stock_close_actions.models import ClosingAction
from stock_close_actions.provenance import StockProvenance
from stock_close_actions.settings import StockCloseActionsSettings
from stock_close_actions.three_bands import ThreeBandClassifier


@dataclass(frozen=True, slots=True)
class RpsStockCloseActionsBuilder(
    DatasetBuilder[
        ClosingAction[DirectionBand, Gesture], StockProvenance[DirectionBand, Gesture]
    ]
):
    plan: StockCloseActionsSettings
    source: PriceSource
    deadband: Decimal
    down: Gesture
    same: Gesture
    up: Gesture

    @override
    def build(
        self,
    ) -> DatasetArtifact[
        ClosingAction[DirectionBand, Gesture], StockProvenance[DirectionBand, Gesture]
    ]:
        classifier = ThreeBandClassifier(self.deadband)
        mapping = BijectiveChoiceMapping(
            tuple(DirectionBand),
            STANDARD_GAME.catalogue,
            (
                (DirectionBand.DOWN, self.down),
                (DirectionBand.SAME, self.same),
                (DirectionBand.UP, self.up),
            ),
        )
        return self.plan.builder(self.source, classifier, mapping).build()
