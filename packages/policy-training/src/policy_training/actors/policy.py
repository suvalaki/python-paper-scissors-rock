"""Policies receive permitted feedback; the collector never updates them twice."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.feedback import (
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import PlayerTransition, Terminated
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.shape import TableShape
from policy_training.actors.base import CollectionActor
from policy_training.base import Opponent
from policy_training.stages import TrainingStage


@dataclass(frozen=True, slots=True)
class PolicyActor[ActionT: Hashable](CollectionActor[ActionT]):
    opponent: Opponent[ActionT]
    delivery_stage = TrainingStage.FEEDBACK

    @override
    def start(self, observation: MatrixObservation[ActionT], shape: TableShape) -> None:
        self.opponent.receive(
            SessionStarted(
                observation.state.context.session, observation.player, observation
            )
        )

    @override
    def choose(
        self,
        decision: DecisionId,
        observation: MatrixObservation[ActionT],
        state: StateId,
    ) -> ActionT:
        return self.opponent.policy.choose(observation)

    @override
    def deliver(
        self,
        sample: LearningSample[StateId, ActionT],
        transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
    ) -> None:
        self.opponent.receive(
            RoundCompleted(
                sample.decision, transition.before.player, transition, sample.boundary
            )
        )

    @override
    def finish(
        self, observation: MatrixObservation[ActionT], boundary: RoundBoundary
    ) -> None:
        reason = (
            SessionEndReason.ENVIRONMENT_TERMINATED
            if isinstance(boundary, Terminated)
            else SessionEndReason.ROUND_BUDGET_REACHED
        )
        self.opponent.receive(
            SessionFinished(
                observation.state.context.session,
                observation.player,
                observation.state.completed_rounds,
                reason,
            )
        )

    @override
    def quarantine(self) -> None:
        # A reconstructible opponent is discarded on failure, never resumed/reused.
        pass
