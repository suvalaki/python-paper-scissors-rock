"""Regeneration starts the same owned stream; no process-global seeding."""

from collections.abc import Hashable
from dataclasses import dataclass
from platform import python_implementation, python_version
from random import Random
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.frozen_history import FrozenHistory
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import ActionPoint, DatasetArtifact, HistoryExtent
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count
from seeded_random_actions.provenance import RandomProvenance


@dataclass(frozen=True, slots=True)
class SeededRandomActionsBuilder[ActionT: Hashable](
    DatasetBuilder[ActionPoint[ActionT], RandomProvenance[ActionT]]
):
    catalogue: ChoiceCatalogue[ActionT]
    record_count: int
    seed: int
    limits: DatasetLimits = DEFAULT_LIMITS

    def __post_init__(self) -> None:
        self.limits.require(self.record_count)
        require_count(self.seed, minimum=0, name="dataset seed")

    @override
    def build(self) -> DatasetArtifact[ActionPoint[ActionT], RandomProvenance[ActionT]]:
        # Deterministic game data uses an owned stream, never cryptographic material.
        random = Random(self.seed)  # nosec B311
        records = tuple(
            ActionPoint(index, random.choice(self.catalogue.actions))  # nosec B311
            for index in range(self.record_count)
        )
        provenance = RandomProvenance(
            self.catalogue, self.seed, python_implementation(), python_version()
        )
        return DatasetArtifact(
            FrozenHistory(records),
            HistoryExtent(len(records), len(records)),
            provenance,
        )
