"""Plan ownership is explicit for every persistent learner and opponent."""

from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.players import PlayerPair
from policy_training.actors.base import CollectionActor
from skrl_policy_support.snapshots import BackendSnapshot


class ParticipantsPlan[ActionT: Hashable](Protocol):
    def require_segments(self, start: int, count: int) -> None: ...
    def actors(self, segment: int) -> PlayerPair[CollectionActor[ActionT]]: ...
    def snapshots(self) -> tuple[BackendSnapshot[ActionT], ...]: ...
    def restore(self, snapshots: tuple[BackendSnapshot[ActionT], ...]) -> None: ...
