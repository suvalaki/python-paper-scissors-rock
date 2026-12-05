"""Bind the declared game without duplicating generation."""

from dataclasses import dataclass
from typing import override

from dataset_support.base import DatasetBuilder
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.models import ActionPoint, DatasetArtifact
from fixed_actions.builder import FixedActionsBuilder
from fixed_actions.provenance import FixedProvenance
from rps_game_definition.game import STANDARD_GAME, Gesture


@dataclass(frozen=True, slots=True)
class RpsFixedActionsBuilder(
    DatasetBuilder[ActionPoint[Gesture], FixedProvenance[Gesture]]
):
    choice: Gesture
    record_count: int
    limits: DatasetLimits = DEFAULT_LIMITS

    @override
    def build(self) -> DatasetArtifact[ActionPoint[Gesture], FixedProvenance[Gesture]]:
        return FixedActionsBuilder(
            STANDARD_GAME.catalogue, self.choice, self.record_count, self.limits
        ).build()
