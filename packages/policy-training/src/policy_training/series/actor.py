"""A source actor supplies hidden actions; the existing collector alone commits."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Continuing, PlayerTransition
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.shape import TableShape
from policy_training.actors.base import CollectionActor
from policy_training.series.delivery import require_delivery
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries
from policy_training.series.state import (
    CursorState,
    FaultedCursor,
    FinishedCursor,
    PendingCursor,
    ReadyCursor,
    UnstartedCursor,
    is_pending,
    is_ready,
)
from policy_training.stages import TrainingStage


class SeriesActor[ActionT: Hashable](CollectionActor[ActionT]):
    delivery_stage = TrainingStage.FEEDBACK

    def __init__(self, series: ActionSeries[ActionT], interval: SeriesSlice) -> None:
        if interval.stop > len(series.actions):
            raise ValueError("source cursor exceeds the immutable snapshot")
        self._series, self._interval = series, interval
        self._state: CursorState[ActionT] = UnstartedCursor()

    @property
    def cursor(self) -> int:
        return (
            self._interval.start
            if isinstance(self._state, UnstartedCursor)
            else self._state.index
        )

    @override
    def start(self, observation: MatrixObservation[ActionT], shape: TableShape) -> None:
        if not isinstance(self._state, UnstartedCursor):
            raise RuntimeError("a source actor starts only once")
        if (
            observation.actions != self._series.catalogue.actions
            or observation.state.completed_rounds != 0
            or shape.choice_count != len(self._series.catalogue.actions)
        ):
            raise ValueError(
                "source requires its declared catalogue and a cold-start observation"
            )
        self._state = ReadyCursor(self._interval.start, observation, Continuing())

    @override
    def choose(
        self,
        decision: DecisionId,
        observation: MatrixObservation[ActionT],
        state: StateId,
    ) -> ActionT:
        current = self._state
        if is_pending(current):
            if (
                decision != current.decision
                or observation != current.observation
                or state != current.encoded_state
            ):
                raise ValueError("a different source decision is already pending")
            return current.action
        if not is_ready(current):
            raise RuntimeError("source actor is not ready for a decision")
        if current.index == self._interval.stop:
            raise ValueError("source cursor is exhausted")
        if (
            observation != current.observation
            or decision.session != observation.state.context.session
            or decision.round_number != observation.state.completed_rounds + 1
        ):
            raise ValueError(
                "source decision does not match the current permitted snapshot"
            )
        action = self._series.actions[current.index]
        self._state = PendingCursor(current.index, decision, observation, state, action)
        return action

    @override
    def deliver(
        self,
        sample: LearningSample[StateId, ActionT],
        transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
    ) -> None:
        pending = self._state
        if not is_pending(pending):
            raise RuntimeError("source delivery has no prepared action")
        require_delivery(pending, sample, transition, self._interval)
        self._state = ReadyCursor(pending.index + 1, transition.after, sample.boundary)

    @override
    def finish(
        self, observation: MatrixObservation[ActionT], boundary: RoundBoundary
    ) -> None:
        current = self._state
        if not is_ready(current) or current.index != self._interval.stop:
            raise RuntimeError(
                "source cannot finish with missing delivery or unused actions"
            )
        if observation != current.observation or boundary != current.boundary:
            raise ValueError(
                "source finish differs from the final committed observation/boundary"
            )
        self._state = FinishedCursor(current.index)

    @override
    def quarantine(self) -> None:
        self._state = FaultedCursor(self.cursor)
