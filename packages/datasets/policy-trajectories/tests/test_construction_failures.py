"""Before-run failure and process interruption still release owned policies."""

from dataclasses import dataclass
from typing import override

import pytest
from dataset_tests.trajectory_support import GAME, Fault, ProbeFactory, ProbePolicy

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixObservation
from policy_trajectories.base import ManagedPolicy, TrajectoryPolicyFactory
from policy_trajectories.builder import PolicyTrajectoriesBuilder
from policy_trajectories.errors import TrajectoryConstructionError
from policy_trajectories.provenance import FactoryRecipe


@dataclass(frozen=True)
class BrokenFactory(TrajectoryPolicyFactory[str]):
    recipe = FactoryRecipe("broken", "1", "fixture")

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        raise RuntimeError("construction failed")


def test_second_construction_failure_closes_first_policy() -> None:
    first = ProbeFactory("left")
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        first, BrokenFactory()
    )
    with pytest.raises(TrajectoryConstructionError) as caught:
        PolicyTrajectoriesBuilder(GAME, factories, 1, 2, 0).build()
    assert isinstance(caught.value.__cause__, RuntimeError)
    assert str(caught.value.__cause__) == "construction failed"
    assert first.created[0].closes == 1


@dataclass(frozen=True)
class InterruptingConstructionFactory(TrajectoryPolicyFactory[str]):
    recipe = FactoryRecipe("interrupt-construction", "1", "fixture")

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        raise KeyboardInterrupt("construction interrupted")


def test_construction_interrupt_survives_close_failure() -> None:
    first = ProbeFactory("left", Fault.CLOSE)
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        first, InterruptingConstructionFactory()
    )
    with pytest.raises(KeyboardInterrupt, match="construction interrupted") as caught:
        PolicyTrajectoriesBuilder(GAME, factories, 1, 2, 0).build()
    assert isinstance(caught.value.__cause__, RuntimeError)
    assert first.created[0].closes == 1


class InterruptedIdentityPolicy(ProbePolicy):
    @property
    @override
    def identity(self) -> object:
        raise SystemExit(9)


def test_identity_interrupt_survives_candidate_close_failure() -> None:
    policy = InterruptedIdentityPolicy("left", Fault.CLOSE)
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        HeldFactory(policy), ProbeFactory("right")
    )
    with pytest.raises(SystemExit) as caught:
        PolicyTrajectoriesBuilder(GAME, factories, 1, 2, 0).build()
    assert caught.value.code == 9
    assert isinstance(caught.value.__cause__, RuntimeError)
    assert policy.closes == 1


class InterruptedPolicy(ProbePolicy):
    @override
    def choose(self, observation: MatrixObservation[str], /) -> str:
        raise KeyboardInterrupt


@dataclass(frozen=True)
class HeldFactory(TrajectoryPolicyFactory[str]):
    policy: ProbePolicy
    recipe = FactoryRecipe("interrupted", "1", "fixture")

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        return self.policy


def test_process_control_propagates_after_runtime_cleanup() -> None:
    policy, second = InterruptedPolicy("left"), ProbeFactory("right")
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        HeldFactory(policy), second
    )
    with pytest.raises(KeyboardInterrupt):
        PolicyTrajectoriesBuilder(GAME, factories, 1, 2, 0).build()
    assert policy.closes == second.created[0].closes == 1


class BadIdentityPolicy(ProbePolicy):
    @property
    @override
    def identity(self) -> object:
        raise RuntimeError("identity failed")


def test_failed_identity_lookup_closes_transferred_policy() -> None:
    policy = BadIdentityPolicy("left")
    first: TrajectoryPolicyFactory[str] = HeldFactory(policy)
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        first, ProbeFactory("right")
    )
    with pytest.raises(TrajectoryConstructionError) as caught:
        PolicyTrajectoriesBuilder(GAME, factories, 1, 2, 0).build()
    assert str(caught.value.__cause__) == "identity failed"
    assert policy.closes == 1


class LaterFailureFactory(ProbeFactory):
    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        if self.created:
            raise RuntimeError("later construction failed")
        return super().build(catalogue, seed)


def test_later_construction_failure_retains_completed_segments() -> None:
    first = LaterFailureFactory("left")
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        first, ProbeFactory("right")
    )
    with pytest.raises(TrajectoryConstructionError) as caught:
        PolicyTrajectoriesBuilder(GAME, factories, 2, 2, 0).build()
    assert len(caught.value.committed) == 2
    assert str(caught.value.__cause__) == "later construction failed"
    assert first.created[0].closes == 1
