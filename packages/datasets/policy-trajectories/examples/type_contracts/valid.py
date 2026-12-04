from dataset_support.materialized import MaterializedRound
from dataset_support.models import DatasetArtifact
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from policy_trajectories.base import TrajectoryPolicyFactory
from policy_trajectories.builder import PolicyTrajectoriesBuilder
from policy_trajectories.provenance import TrajectoryProvenance


def materialize(
    specification: MatrixSpecification[int], factory: TrajectoryPolicyFactory[int]
) -> DatasetArtifact[
    MaterializedRound[MatrixObservation[int], int], TrajectoryProvenance[int]
]:
    return PolicyTrajectoriesBuilder(
        specification, PlayerPair(factory, factory), 1, 3, 0
    ).build()
