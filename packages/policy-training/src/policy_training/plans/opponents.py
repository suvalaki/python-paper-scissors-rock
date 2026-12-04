"""One retained learner; each scheduled opponent is reconstructed per segment."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from policy_training.actors.base import CollectionActor
from policy_training.actors.learner import LearnerActor
from policy_training.actors.policy import PolicyActor
from policy_training.base import BoundLearner, OpponentFactory
from policy_training.plans.base import ParticipantsPlan
from policy_training.seeds import derived_seed
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class OpponentsPlan[ActionT: Hashable](ParticipantsPlan[ActionT]):
    catalogue: ChoiceCatalogue[ActionT]
    player: PlayerId
    backend: BoundLearner[ActionT]
    opponents: tuple[OpponentFactory[ActionT], ...]
    seed: int

    @override
    def require_segments(self, start: int, count: int) -> None:
        # Reconstructible policy schedules have no finite source extent.
        pass

    @override
    def actors(self, segment: int) -> PlayerPair[CollectionActor[ActionT]]:
        factory = self.opponents[segment % len(self.opponents)]
        peer = PolicyActor(
            factory.build(self.catalogue, derived_seed(self.seed, segment, "opponent"))
        )
        learner = LearnerActor(self.backend)
        return (
            PlayerPair(learner, peer)
            if self.player is PlayerId.FIRST
            else PlayerPair(peer, learner)
        )

    @override
    def snapshots(self) -> tuple[BackendSnapshot[ActionT], ...]:
        return (self.backend.snapshot(),)

    @override
    def restore(self, snapshots: tuple[BackendSnapshot[ActionT], ...]) -> None:
        if len(snapshots) != 1:
            raise ValueError("opponent training owns exactly one persistent learner")
        self.backend.restore(snapshots[0])
