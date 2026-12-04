"""Publish a bounded one-player series, without advancing any environment."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.frozen_history import FrozenHistory
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import ActionPoint, DatasetArtifact, HistoryExtent
from fixed_actions.provenance import FixedProvenance
from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class FixedActionsBuilder[ActionT: Hashable](
    DatasetBuilder[ActionPoint[ActionT], FixedProvenance[ActionT]]
):
    catalogue: ChoiceCatalogue[ActionT]
    choice: ActionT
    record_count: int
    limits: DatasetLimits = DEFAULT_LIMITS

    def __post_init__(self) -> None:
        self.limits.require(self.record_count)
        if self.choice not in self.catalogue.actions:
            raise ValueError("fixed choice is outside the declared catalogue")

    @override
    def build(self) -> DatasetArtifact[ActionPoint[ActionT], FixedProvenance[ActionT]]:
        choice = self.catalogue.actions[self.catalogue.actions.index(self.choice)]
        records = tuple(
            ActionPoint(index, choice) for index in range(self.record_count)
        )
        return DatasetArtifact(
            FrozenHistory(records),
            HistoryExtent(len(records), len(records)),
            FixedProvenance(self.catalogue, choice),
        )
