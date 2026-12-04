"""Existing runtime delivery, ownership and exact matrix records are reused."""

from dataclasses import dataclass
from typing import cast, override

import pytest
from dataset_tests.trajectory_support import GAME, Fault, ProbeFactory, ProbePolicy

from dataset_support.limits import DatasetLimits
from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import RoundCompleted, SessionFinished, SessionStarted
from game_engine.domain.outcomes import FailedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Continuing
from policy_trajectories.base import ManagedPolicy, TrajectoryPolicyFactory
from policy_trajectories.builder import PolicyTrajectoriesBuilder
from policy_trajectories.errors import TrajectoryBuildError, TrajectoryConstructionError
from policy_trajectories.provenance import FactoryRecipe
from policy_trajectories.settings import PolicyTrajectoriesSettings


def factories(
    first: ProbeFactory, second: ProbeFactory
) -> PlayerPair[TrajectoryPolicyFactory[str]]:
    return PlayerPair(first, second)


def test_complete_segments_have_private_feedback_and_reset_state() -> None:
    first, second = ProbeFactory("left"), ProbeFactory("right")
    result = (
        PolicyTrajectoriesSettings(segments=2, rounds_per_segment=3, seed=7)
        .builder(GAME, factories(first, second))
        .build()
    )
    records = result.history.snapshot()
    assert len(records) == result.extent.record_count == 6
    assert [c.seed for c in result.provenance.contexts] == [7, 8]
    assert len(set(c.session for c in result.provenance.contexts)) == 2
    assert all(
        isinstance(r.boundary, RoundLimitReached) == (index % 3 == 2)
        for index, r in enumerate(records)
    )
    assert all(isinstance(r.transition.ending, Continuing) for r in records)
    for policy in first.created + second.created:
        assert policy.closes == 1
        assert isinstance(policy.events[0], SessionStarted)
        assert isinstance(policy.events[-1], SessionFinished)
        assert sum(isinstance(e, RoundCompleted) for e in policy.events) == 3
        assert [o.state.completed_rounds for o in policy.observations] == [0, 1, 2]
    for item in records:
        a, b = item.transition.players.first, item.transition.players.second
        assert a.before.state == b.before.state
        assert a.after.state == b.after.state
        assert a.reward.value == -1 and b.reward.value == 1
    assert records[3].transition.players.first.before.state.scores.first.value == 0


@pytest.mark.parametrize(
    "fault,committed",
    [(Fault.CHOOSE, 0), (Fault.ROUND, 1), (Fault.FINISH, 2), (Fault.CLOSE, 2)],
)
def test_incomplete_delivery_or_cleanup_never_publishes(
    fault: Fault, committed: int
) -> None:
    first, second = ProbeFactory("left", fault), ProbeFactory("right")
    with pytest.raises(TrajectoryBuildError) as caught:
        PolicyTrajectoriesBuilder(GAME, factories(first, second), 1, 2, 0).build()
    assert len(caught.value.committed) == committed
    assert caught.value.report.outcome.progress.completed_rounds == committed
    assert first.created[0].closes == second.created[0].closes == 1
    assert (
        isinstance(caught.value.report.outcome, FailedSession)
        or caught.value.report.diagnostics
    )


@dataclass(frozen=True)
class ReusedFactory(TrajectoryPolicyFactory[str]):
    policy: ProbePolicy
    recipe = FactoryRecipe("invalid-shared", "1", "fixture")

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        return self.policy


def test_shared_instance_between_players_is_rejected_and_closed_once() -> None:
    policy = ProbePolicy("left")
    shared: TrajectoryPolicyFactory[str] = ReusedFactory(policy)
    with pytest.raises(TrajectoryConstructionError) as caught:
        PolicyTrajectoriesBuilder(GAME, PlayerPair(shared, shared), 1, 2, 0).build()
    assert isinstance(caught.value.__cause__, ValueError)
    assert policy.closes == 1


def test_shared_instance_across_resets_is_rejected() -> None:
    policy = ProbePolicy("left")
    shared: TrajectoryPolicyFactory[str] = ReusedFactory(policy)
    other: TrajectoryPolicyFactory[str] = ProbeFactory("right")
    with pytest.raises(TrajectoryConstructionError) as caught:
        PolicyTrajectoriesBuilder(GAME, PlayerPair(shared, other), 2, 2, 0).build()
    assert len(caught.value.committed) == 2
    assert isinstance(caught.value.__cause__, ValueError)
    assert policy.closes == 1


@pytest.mark.parametrize("count", [0, -1, True, 1.0])
def test_invalid_extent_precedes_factories(count: object) -> None:
    first, second = ProbeFactory("left"), ProbeFactory("right")
    with pytest.raises(ValueError):
        PolicyTrajectoriesBuilder(
            GAME, factories(first, second), cast("int", count), 2, 0
        )
    assert not first.created and not second.created


def test_total_allocation_guard_precedes_factories() -> None:
    first, second = ProbeFactory("left"), ProbeFactory("right")
    with pytest.raises(ValueError, match="construction limit"):
        PolicyTrajectoriesBuilder(
            GAME, factories(first, second), 2, 3, 0, DatasetLimits(5)
        )
    assert not first.created and not second.created
