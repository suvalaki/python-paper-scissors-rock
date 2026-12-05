"""A direct runtime run using the recorded context produces identical records."""

from typing import TYPE_CHECKING

from dataset_tests.trajectory_support import GAME, ProbeFactory

from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.session import SessionPlan
from policy_trajectories.builder import PolicyTrajectoriesBuilder

if TYPE_CHECKING:
    from policy_trajectories.base import TrajectoryPolicyFactory


def test_exact_runtime_equivalence_and_both_observation_snapshots() -> None:
    first, second = ProbeFactory("left"), ProbeFactory("right")
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(first, second)
    artifact = PolicyTrajectoriesBuilder(GAME, factories, 1, 3, 4).build()
    history = InMemoryHistory[Transition[MatrixObservation[str], str]]()
    p1, p2 = first.build(GAME.catalogue, 4), second.build(GAME.catalogue, 5)
    report = SessionPlan(
        artifact.provenance.contexts[0],
        3,
        MatrixEnvironment(ZeroSumMatrixRules(GAME)),
        PlayerPair(AiParticipant(p1), AiParticipant(p2)),
        lambda: history,
        NullRenderer(),
        PlayerPair((p1,), (p2,)),
        (p1, p2),
    ).run()
    assert report.outcome.progress.completed_rounds == 3
    assert not report.diagnostics
    assert (
        tuple(item.transition for item in artifact.history.snapshot())
        == history.snapshot()
    )
    assert first.created[0].observations == first.created[1].observations
    assert second.created[0].observations == second.created[1].observations
