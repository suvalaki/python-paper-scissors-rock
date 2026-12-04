"""Build finite stock actions from a validated source and injected typed strategies."""

from collections.abc import Hashable
from dataclasses import dataclass
from itertools import pairwise
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.frozen_history import FrozenHistory
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import DatasetArtifact, HistoryExtent
from stock_close_actions.arithmetic import percentage_change
from stock_close_actions.base import ChoiceMapping, DeltaClassifier, PriceSource
from stock_close_actions.mapping import BijectiveChoiceMapping
from stock_close_actions.models import ClosingAction
from stock_close_actions.prices import PriceRequest
from stock_close_actions.provenance import StockProvenance


@dataclass(frozen=True, slots=True)
class StockCloseActionsBuilder[BandT: Hashable, ActionT: Hashable](
    DatasetBuilder[ClosingAction[BandT, ActionT], StockProvenance[BandT, ActionT]]
):
    request: PriceRequest
    source: PriceSource
    classifier: DeltaClassifier[BandT]
    mapping: ChoiceMapping[BandT, ActionT]
    limits: DatasetLimits = DEFAULT_LIMITS

    def __post_init__(self) -> None:
        self.limits.require(self.request.close_count - 1)
        if self.classifier.identity.bands != self.mapping.bands:
            raise ValueError(
                "classifier bands and mapping must agree in identity and order"
            )
        verified = BijectiveChoiceMapping(
            self.mapping.bands, self.mapping.catalogue, self.mapping.pairs
        )
        if any(
            self.mapping.choice(band) != verified.choice(band)
            for band in self.mapping.bands
        ):
            raise ValueError("mapping operations differ from declared assignments")

    @override
    def build(
        self,
    ) -> DatasetArtifact[
        ClosingAction[BandT, ActionT], StockProvenance[BandT, ActionT]
    ]:
        snapshot = self.source.load(self.request)
        if snapshot.request != self.request:
            raise ValueError(
                "price source returned a different request/instrument/basis"
            )
        records: list[ClosingAction[BandT, ActionT]] = []
        for ordinal, (previous, current) in enumerate(pairwise(snapshot.closes)):
            delta = percentage_change(previous.value, current.value)
            band = self.classifier.classify(delta)
            records.append(
                ClosingAction(
                    ordinal, previous, current, delta, band, self.mapping.choice(band)
                )
            )
        provenance = StockProvenance(
            snapshot,
            self.classifier.identity,
            self.mapping.catalogue,
            self.mapping.pairs,
        )
        count = len(records)
        return DatasetArtifact(
            FrozenHistory(tuple(records)),
            HistoryExtent(count, count, source_predecessors=1),
            provenance,
        )
