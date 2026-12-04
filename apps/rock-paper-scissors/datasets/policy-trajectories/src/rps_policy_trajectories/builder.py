"""Compose the concrete game and factories with the reusable materializer."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from dataset_support.base import DatasetBuilder
from dataset_support.materialized import MaterializedRound
from dataset_support.models import DatasetArtifact
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from policy_trajectories.provenance import TrajectoryProvenance
from policy_trajectories.settings import PolicyTrajectoriesSettings
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from rps_policy_trajectories.policies import (
    RpsTrajectoryPolicyFactory,
    TrajectoryPolicySettings,
)

if TYPE_CHECKING:
    from policy_trajectories.base import TrajectoryPolicyFactory


@dataclass(frozen=True, slots=True)
class RpsPolicyTrajectoriesBuilder(
    DatasetBuilder[
        MaterializedRound[MatrixObservation[Gesture], Gesture],
        TrajectoryProvenance[Gesture],
    ]
):
    plan: PolicyTrajectoriesSettings
    first: TrajectoryPolicySettings
    second: TrajectoryPolicySettings

    @override
    def build(
        self,
    ) -> DatasetArtifact[
        MaterializedRound[MatrixObservation[Gesture], Gesture],
        TrajectoryProvenance[Gesture],
    ]:
        factories: PlayerPair[TrajectoryPolicyFactory[Gesture]] = PlayerPair(
            RpsTrajectoryPolicyFactory(self.first),
            RpsTrajectoryPolicyFactory(self.second),
        )
        return self.plan.builder(STANDARD_GAME, factories).build()
