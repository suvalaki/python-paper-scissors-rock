"""The runtime is the sole live driver; output freezes only after finalization."""

from collections.abc import Hashable, Sequence

from dataset_support.materialized import MaterializedRound
from game_engine.domain.boundaries import classify_round_boundary
from game_engine.domain.identities import SessionContext
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.session import SessionPlan
from policy_trajectories.base import TrajectoryPolicyFactory
from policy_trajectories.cleanup import ConstructionCleanup
from policy_trajectories.errors import TrajectoryBuildError
from policy_trajectories.instances import PolicyInstances


def materialize_segment[ActionT: Hashable](
    specification: MatrixSpecification[ActionT],
    context: SessionContext,
    rounds: int,
    factories: PlayerPair[TrajectoryPolicyFactory[ActionT]],
    instances: PolicyInstances[ActionT],
    policy_seed: int,
    previous: Sequence[MaterializedRound[MatrixObservation[ActionT], ActionT]],
) -> tuple[MaterializedRound[MatrixObservation[ActionT], ActionT], ...]:
    history = InMemoryHistory[Transition[MatrixObservation[ActionT], ActionT]]()
    with ConstructionCleanup() as cleanup:
        first = instances.create(
            factories.first, specification.catalogue, policy_seed, cleanup
        )
        second = instances.create(
            factories.second, specification.catalogue, policy_seed + 1, cleanup
        )
        plan = SessionPlan(
            context,
            rounds,
            MatrixEnvironment(ZeroSumMatrixRules(specification)),
            PlayerPair(AiParticipant(first), AiParticipant(second)),
            lambda: history,
            NullRenderer(),
            PlayerPair((first,), (second,)),
            (first, second),
        )
        cleanup.pop_all()  # Ownership transfers once to the fresh runtime plan.
        report = plan.run()
    if not isinstance(report.outcome, CompletedSession) or report.diagnostics:
        raise TrajectoryBuildError(
            report, tuple(item.transition for item in previous) + history.snapshot()
        )
    return tuple(
        MaterializedRound(
            record,
            classify_round_boundary(
                record.ending,
                round_number=record.decision.round_number,
                round_limit=rounds,
            ),
        )
        for record in history.snapshot()
    )
