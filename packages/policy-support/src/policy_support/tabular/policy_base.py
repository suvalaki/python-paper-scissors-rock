"""Bounded game feedback lifecycle shared by distinct table-policy components."""

from abc import ABC, abstractmethod
from collections.abc import Hashable
from typing import override

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import (
    PolicyFeedback,
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Continuing
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.models import LearningSample, PreparedDecision
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.policy_context import (
    Chosen,
    Ended,
    Faulted,
    Idle,
    PolicyContext,
    PolicyPhase,
    Ready,
    is_chosen,
    is_live,
)
from policy_support.tabular.space import HistorySpace
from policy_support.validation import completed_sample, validate_start


class TablePolicy[ActionT: Hashable](
    FeedbackPolicy[MatrixObservation[ActionT], ActionT], ABC
):
    def __init__(
        self,
        catalogue: ChoiceCatalogue[ActionT],
        space: HistorySpace,
        objective: ContinuingDiscountedReward,
    ) -> None:
        self._catalogue, self._space, self._objective = catalogue, space, objective
        self._encoder = JointHistoryEncoder(catalogue, space)
        self._phase: PolicyPhase[ActionT] = Idle()

    @override
    def choose(self, observation: MatrixObservation[ActionT], /) -> ActionT:
        phase = self._phase
        if not is_live(phase) or observation != phase.context.observation:
            raise ValueError("choose requires the current live policy observation")
        if is_chosen(phase):
            return phase.prepared.action
        decision = DecisionId(
            observation.state.context.session, observation.state.completed_rounds + 1
        )
        try:
            action = self._select(decision, phase.context.state)
            if action not in self._catalogue.actions:
                raise ValueError("selected action is outside the catalogue")
        except BaseException:
            self._fault()
            raise
        self._phase = Chosen(
            phase.context, PreparedDecision(decision, phase.context.state, action)
        )
        return action

    @override
    def receive(
        self, event: PolicyFeedback[MatrixObservation[ActionT], ActionT], /
    ) -> None:
        if isinstance(event, SessionStarted):
            self._start(event)
        elif isinstance(event, RoundCompleted):
            self._complete(event)
        else:
            self._finish(event)

    def _start(self, event: SessionStarted[MatrixObservation[ActionT]]) -> None:
        if not isinstance(self._phase, Idle):
            raise ValueError("finish or explicitly restore this policy before reuse")
        validate_start(event, self._catalogue.actions)
        metadata = TableMetadata(
            event.observation.specification,
            event.player,
            self._space.shape,
            self._objective,
        )
        self._on_start(metadata, event)
        self._phase = Ready(PolicyContext(event.observation, StateId(0)))

    def _complete(
        self, event: RoundCompleted[MatrixObservation[ActionT], ActionT]
    ) -> None:
        phase = self._phase
        if not is_chosen(phase):
            raise ValueError("completed feedback needs a chosen decision")
        revealed = completed_sample(phase.context.observation, event)
        if (
            event.decision != phase.prepared.decision
            or event.transition.action != phase.prepared.action
        ):
            raise ValueError("completed feedback must match the chosen action")
        following = self._encoder.advance(
            phase.context.state, JointMove(revealed.own, revealed.opponent)
        )
        sample = LearningSample(
            event.decision,
            phase.context.state,
            phase.prepared.action,
            event.transition.reward,
            following,
            event.boundary,
        )
        try:
            self._learn(sample)
        except BaseException:
            self._fault()
            raise
        context = PolicyContext(event.transition.after, following)
        self._phase = (
            Ready(context)
            if isinstance(event.boundary, Continuing)
            else Ended(context, event.boundary)
        )

    def _finish(self, event: SessionFinished) -> None:
        phase = self._phase
        if isinstance(phase, (Idle, Faulted)):
            return
        current = phase.context.observation
        if (
            event.session != current.state.context.session
            or event.player != current.player
        ):
            raise ValueError("session finish must identify the active player/session")
        if event.completed_rounds != current.state.completed_rounds or (
            not isinstance(phase, Ended)
            and event.reason
            in (
                SessionEndReason.ROUND_BUDGET_REACHED,
                SessionEndReason.ENVIRONMENT_TERMINATED,
            )
        ):
            self._fault()
            raise ValueError(
                "committed feedback is missing or its ending is inconsistent"
            )
        self._on_finish()
        self._phase = Idle()

    def _fault(self) -> None:
        self._phase = Faulted()
        self._on_fault()

    def _require_inactive(self) -> None:
        if not isinstance(self._phase, (Idle, Faulted)):
            raise RuntimeError("finish the active session before changing learned data")

    @abstractmethod
    def _on_start(
        self,
        metadata: TableMetadata[ActionT],
        event: SessionStarted[MatrixObservation[ActionT]],
    ) -> None: ...
    @abstractmethod
    def _select(self, decision: DecisionId, state: StateId) -> ActionT: ...
    @abstractmethod
    def _learn(self, sample: LearningSample[StateId, ActionT]) -> None: ...
    @abstractmethod
    def _on_finish(self) -> None: ...
    @abstractmethod
    def _on_fault(self) -> None: ...
