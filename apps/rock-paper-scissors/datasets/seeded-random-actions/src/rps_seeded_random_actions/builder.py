"""Bind the declared catalogue while retaining an owned seeded stream."""

from dataclasses import dataclass
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import ActionPoint, DatasetArtifact
from rps_game_definition.game import STANDARD_GAME, Gesture
from seeded_random_actions.builder import SeededRandomActionsBuilder
from seeded_random_actions.provenance import RandomProvenance


@dataclass(frozen=True, slots=True)
class RpsSeededRandomActionsBuilder(
    DatasetBuilder[ActionPoint[Gesture], RandomProvenance[Gesture]]
):
    record_count: int
    seed: int
    limits: DatasetLimits = DEFAULT_LIMITS

    @override
    def build(self) -> DatasetArtifact[ActionPoint[Gesture], RandomProvenance[Gesture]]:
        return SeededRandomActionsBuilder(
            STANDARD_GAME.catalogue, self.record_count, self.seed, self.limits
        ).build()
