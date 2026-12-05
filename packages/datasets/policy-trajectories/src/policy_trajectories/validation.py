"""Replay the declared matrix/reset recipe to certify every stored transition."""

from collections.abc import Hashable

from dataset_support.materialized import MaterializedRound
from game_engine.domain.boundaries import classify_round_boundary
from game_engine.domain.decisions import JointAction
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_trajectories.provenance import TrajectoryProvenance


def validate_trajectory[ActionT: Hashable](
    records: tuple[MaterializedRound[MatrixObservation[ActionT], ActionT], ...],
    provenance: TrajectoryProvenance[ActionT],
) -> None:
    rounds = provenance.rounds_per_segment
    if len(records) != len(provenance.contexts) * rounds:
        raise ValueError("a complete trajectory must contain every declared round")
    for segment, context in enumerate(provenance.contexts):
        environment = MatrixEnvironment(ZeroSumMatrixRules(provenance.specification))
        environment.reset(context)
        for number in range(1, rounds + 1):
            materialized = records[segment * rounds + number - 1]
            record = materialized.transition
            actions = PlayerPair(
                record.players.first.action, record.players.second.action
            )
            expected = environment.step(JointAction(record.decision, actions))
            boundary = classify_round_boundary(
                expected.ending, round_number=number, round_limit=rounds
            )
            if record != expected or materialized.boundary != boundary:
                raise ValueError(
                    "trajectory differs from its declared matrix/reset/boundary recipe"
                )
