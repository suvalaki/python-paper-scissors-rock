"""Retain one learner and consume the next disjoint source segment exactly once."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.validation import require_count
from policy_training.actors.base import CollectionActor
from policy_training.actors.learner import LearnerActor
from policy_training.base import BoundLearner
from policy_training.plans.base import ParticipantsPlan
from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class SeriesPlan[ActionT: Hashable](ParticipantsPlan[ActionT]):
    series: ActionSeries[ActionT]
    interval: SeriesSlice
    rounds: int
    player: PlayerId
    backend: BoundLearner[ActionT]

    def __post_init__(self) -> None:
        require_count(self.rounds, minimum=1, name="segment rounds")
        if (
            self.interval.stop > len(self.series.actions)
            or self.interval.length % self.rounds
        ):
            raise ValueError(
                "source training interval must contain complete available segments"
            )

    @override
    def require_segments(self, start: int, count: int) -> None:
        require_count(start, minimum=0, name="starting segment")
        require_count(count, minimum=0, name="segment count")
        if (start + count) * self.rounds > self.interval.length:
            raise ValueError("requested training segments exhaust the source partition")

    @override
    def actors(self, segment: int) -> PlayerPair[CollectionActor[ActionT]]:
        self.require_segments(segment, 1)
        offset = self.interval.start + segment * self.rounds
        peer: CollectionActor[ActionT] = SeriesActor(
            self.series, SeriesSlice(offset, offset + self.rounds)
        )
        primary: CollectionActor[ActionT] = LearnerActor(self.backend)
        return (
            PlayerPair(primary, peer)
            if self.player is PlayerId.FIRST
            else PlayerPair(peer, primary)
        )

    @override
    def snapshots(self) -> tuple[BackendSnapshot[ActionT], ...]:
        return (self.backend.snapshot(),)

    @override
    def restore(self, snapshots: tuple[BackendSnapshot[ActionT], ...]) -> None:
        if len(snapshots) != 1:
            raise ValueError("dataset training owns exactly one persistent learner")
        self.backend.restore(snapshots[0])
