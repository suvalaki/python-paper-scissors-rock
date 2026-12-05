"""One exclusive driver prepares joint actions then delivers each sample once."""

from collections.abc import Hashable
from dataclasses import dataclass
from enum import Enum, auto
from functools import partial

import torch
from torch import Tensor

from game_engine.contracts.environments.base import Environment
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.contracts.middleware.models import (
    ApplicationScope,
    PlayerScope,
    RoundScope,
)
from game_engine.domain.boundaries import RoundBoundary, classify_round_boundary
from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.middleware.noop import NoopMiddleware
from game_pettingzoo.environment import MatrixParallel
from game_pettingzoo.lifecycle import BridgeStatus
from game_skrl.assembly import wrap_parallel
from policy_support.tabular.identities import StateId
from policy_support.tabular.space import HistorySpace
from policy_training.actors.base import CollectionActor
from policy_training.stages import TrainingStage

_PLAIN = NoopMiddleware[TrainingStage]()


class DriverStatus(Enum):
    CREATED = auto()
    RUNNING = auto()
    FINISHED = auto()
    FAULTED = auto()


@dataclass(frozen=True, slots=True)
class SegmentResult:
    rounds: int
    rewards: PlayerPair[float]
    boundary: RoundBoundary


class SegmentDriver[ActionT: Hashable]:
    def __init__(
        self,
        environment: Environment[
            MatrixState[ActionT], MatrixObservation[ActionT], ActionT
        ],
        specification: MatrixSpecification[ActionT],
        space: HistorySpace,
        rounds: int,
        actors: PlayerPair[CollectionActor[ActionT]],
        middleware: OperationMiddleware[TrainingStage] = _PLAIN,
    ) -> None:
        self.environment, self.specification = environment, specification
        self.actors, self.middleware = actors, middleware
        self.status = DriverStatus.CREATED
        self.collection = wrap_parallel(
            MatrixParallel(environment, specification, space, rounds)
        )

    def run(self, seed: int) -> SegmentResult:
        if self.status is not DriverStatus.CREATED:
            raise RuntimeError("a segment driver can run only once")
        self.status = DriverStatus.RUNNING
        try:
            result = self.middleware.call(
                TrainingStage.SEGMENT, ApplicationScope(), lambda: self._run(seed)
            )
            self._close()
        except BaseException as error:
            self.status = DriverStatus.FAULTED
            for actor in (self.actors.first, self.actors.second):
                try:
                    actor.quarantine()
                except BaseException as secondary:
                    BaseException.add_note(
                        error,
                        f"learner quarantine also raised {type(secondary).__name__}",
                    )
            try:
                self._close()
            except BaseException as secondary:
                BaseException.add_note(
                    error, f"collection cleanup also raised {type(secondary).__name__}"
                )
            raise
        self.status = DriverStatus.FINISHED
        return result

    def _close(self) -> None:
        self.middleware.teardown(
            TrainingStage.CLEANUP, ApplicationScope(), self.collection.close
        )

    def _run(self, seed: int) -> SegmentResult:
        states = self.middleware.call(
            TrainingStage.RESET, ApplicationScope(), lambda: self.collection.reset(seed)
        )
        for player in PlayerId:
            self.actors.for_player(player).start(
                self.environment.observe(player),
                self.collection.environment.history_space.shape,
            )
        while self.collection.status is BridgeStatus.READY:
            states = self._round(states)
        record = self.collection.environment.last_transition
        if record is None:
            raise RuntimeError("completed collection has no committed transition")
        boundary = classify_round_boundary(
            record.ending,
            round_number=record.decision.round_number,
            round_limit=self.collection.environment.round_limit,
        )
        for player in PlayerId:
            self.actors.for_player(player).finish(
                self.environment.observe(player), boundary
            )
        scores = self.environment.state.scores
        return SegmentResult(
            self.environment.state.completed_rounds,
            PlayerPair(scores.first.value, scores.second.value),
            boundary,
        )

    def _round(self, states: PlayerPair[StateId]) -> PlayerPair[StateId]:
        decision = DecisionId(
            self.environment.state.context.session,
            self.environment.state.completed_rounds + 1,
        )
        # Both permitted observations refer to the same pre-commit core snapshot.
        observations = PlayerPair(
            self.environment.observe(PlayerId.FIRST),
            self.environment.observe(PlayerId.SECOND),
        )
        choices = PlayerPair(
            self._choose(PlayerId.FIRST, decision, observations.first, states.first),
            self._choose(PlayerId.SECOND, decision, observations.second, states.second),
        )
        actions = self.middleware.call(
            TrainingStage.ENCODING, RoundScope(decision), lambda: self._tensors(choices)
        )
        samples = self.middleware.call(
            TrainingStage.COLLECTION,
            RoundScope(decision),
            lambda: self.collection.step(actions),
        )
        record = self.collection.environment.last_transition
        if record is None:
            raise RuntimeError("successful collection step has no record")
        for player in PlayerId:
            actor, sample, transition = (
                self.actors.for_player(player),
                samples.for_player(player),
                record.players.for_player(player),
            )
            self.middleware.call(
                actor.delivery_stage,
                PlayerScope(decision, player),
                partial(actor.deliver, sample, transition),
            )
        return PlayerPair(samples.first.next_state, samples.second.next_state)

    def _choose(
        self,
        player: PlayerId,
        decision: DecisionId,
        observation: MatrixObservation[ActionT],
        state: StateId,
    ) -> ActionT:
        actor = self.actors.for_player(player)
        return self.middleware.call(
            TrainingStage.DECISION,
            PlayerScope(decision, player),
            lambda: actor.choose(decision, observation, state),
        )

    def _tensors(self, choices: PlayerPair[ActionT]) -> PlayerPair[Tensor]:
        catalogue = self.specification.catalogue.actions
        return PlayerPair(
            torch.tensor(
                [[catalogue.index(choices.first)]], dtype=torch.int64, device="cpu"
            ),
            torch.tensor(
                [[catalogue.index(choices.second)]], dtype=torch.int64, device="cpu"
            ),
        )
