"""Both self-play learners persist and both must be checkpointed."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.players import PlayerPair
from policy_training.actors.base import CollectionActor
from policy_training.actors.learner import LearnerActor
from policy_training.base import BoundLearner
from policy_training.plans.base import ParticipantsPlan
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class SelfPlayPlan[ActionT: Hashable](ParticipantsPlan[ActionT]):
    backends: PlayerPair[BoundLearner[ActionT]]

    @override
    def require_segments(self, start: int, count: int) -> None:
        # Both policies are owned learners; no external history can be exhausted.
        pass

    @override
    def actors(self, segment: int) -> PlayerPair[CollectionActor[ActionT]]:
        return PlayerPair(
            LearnerActor(self.backends.first), LearnerActor(self.backends.second)
        )

    @override
    def snapshots(self) -> tuple[BackendSnapshot[ActionT], ...]:
        return self.backends.first.snapshot(), self.backends.second.snapshot()

    @override
    def restore(self, snapshots: tuple[BackendSnapshot[ActionT], ...]) -> None:
        if len(snapshots) != 2:
            raise ValueError("self-play must restore both owned learners")
        self.backends.first.restore(snapshots[0])
        self.backends.second.restore(snapshots[1])
