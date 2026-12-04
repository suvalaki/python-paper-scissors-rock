from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from policy_trajectories.base import TrajectoryPolicyFactory
from policy_trajectories.builder import PolicyTrajectoriesBuilder


def invalid(
    specification: MatrixSpecification[int], factory: TrajectoryPolicyFactory[str]
) -> None:
    PolicyTrajectoriesBuilder[int](specification, PlayerPair(factory, factory), 1, 3, 0)
