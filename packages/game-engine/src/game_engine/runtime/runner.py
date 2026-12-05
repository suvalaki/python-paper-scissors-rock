"""Coordinate hidden choices, trusted commitment, and observable lifecycle stages."""

from collections.abc import Callable
from dataclasses import replace
from typing import override

from game_engine.callbacks.events import (
    RoundCommitted,
    RuntimeCallbackEvent,
    SessionEnded,
)
from game_engine.callbacks.null import NoCallbacks
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.environments.base import Environment
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.history.base import SessionHistory
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.middleware.base import (
    OperationMiddleware,
    ResultClassifier,
)
from game_engine.contracts.middleware.models import (
    Completion,
    PlayerScope,
    RoundScope,
    RuntimeStage,
    SessionScope,
)
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.rendering.base import Renderer
from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.decisions import CancelledDecision, JointAction, SelectedAction
from game_engine.domain.feedback import PolicyFeedback, RoundCompleted, SessionStarted
from game_engine.domain.identities import DecisionId, PlayerId, SessionContext
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    CompletionReason,
    FailedSession,
    Failure,
    FailureKind,
    NoProgress,
    RecordedProgress,
    SessionOutcome,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Terminated, Transition
from game_engine.duration.base import SessionDuration
from game_engine.duration.resolve import resolve_duration
from game_engine.middleware.callbacks import CallbackMiddleware
from game_engine.middleware.noop import NoopMiddleware
from game_engine.runtime.finalization import SessionFinalizer
from game_engine.runtime.operations import ComponentError, call_component
from game_engine.runtime.ownership import ResourceOwnership
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.state import ExecutionState


class RoundCompletion[ObservationT, ActionT](
    ResultClassifier[Transition[ObservationT, ActionT] | CancelledDecision]
):
    @override
    def classify(
        self, result: Transition[ObservationT, ActionT] | CancelledDecision, /
    ) -> Completion:
        return (
            Completion.SKIPPED
            if isinstance(result, CancelledDecision)
            else Completion.SUCCESS
        )


class MatchRuntime[StateT, ObservationT, ActionT]:
    """One driver owns environment mutation; optional observers cannot veto results."""

    def __init__(
        self,
        environment: Environment[StateT, ObservationT, ActionT],
        participants: PlayerPair[Participant[ObservationT, ActionT]],
        history_factory: Callable[
            [], SessionHistory[Transition[ObservationT, ActionT]]
        ],
        renderer: Renderer[RuntimeEvent[ObservationT, ActionT]],
        feedback: PlayerPair[
            tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
        ]
        | None = None,
        resources: tuple[SessionResource, ...] = (),
        callbacks: Callbacks[RuntimeCallbackEvent[ObservationT, ActionT]] | None = None,
        ownership: ResourceOwnership | None = None,
    ) -> None:
        self._environment, self._participants = environment, participants
        self._history_factory, self._renderer = history_factory, renderer
        self._feedback: PlayerPair[
            tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
        ] = PlayerPair((), ()) if feedback is None else feedback
        self._ownership = (
            ResourceOwnership(resources) if ownership is None else ownership
        )
        self._callbacks: Callbacks[RuntimeCallbackEvent[ObservationT, ActionT]] = (
            NoCallbacks() if callbacks is None else callbacks
        )
        self._middleware: OperationMiddleware[RuntimeStage] = (
            NoopMiddleware() if callbacks is None else CallbackMiddleware(callbacks)
        )
        self._finalizer = SessionFinalizer(
            self._middleware, self._callbacks, renderer, self._feedback
        )

    def run(
        self, context: SessionContext, rounds: int | SessionDuration
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        resources = self._ownership.claim()
        try:
            return self._run_owned(context, rounds, resources)
        finally:
            self._ownership.release()

    def _run_owned(
        self,
        context: SessionContext,
        rounds: int | SessionDuration,
        resources: tuple[SessionResource, ...],
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        state = ExecutionState[Transition[ObservationT, ActionT]]()
        try:
            self._middleware.call(
                RuntimeStage.SESSION,
                SessionScope(context.session),
                lambda: self._drive(context, rounds, state, resources),
            )
        except BaseException as error:
            state.capture(error)
        finally:
            if state.report is None:
                self._finalizer.finish(state.aborted(context.session), state, resources)
        assert state.report is not None  # nosec B101
        try:
            self._callbacks.publish(SessionEnded(state.report))
        except BaseException as error:
            state.capture(error)
        report = replace(
            state.report, callback_diagnostics=self._callbacks.diagnostics()
        )
        if state.primary is not None:
            raise state.primary
        return report

    def _drive(
        self,
        context: SessionContext,
        rounds: int | SessionDuration,
        state: ExecutionState[Transition[ObservationT, ActionT]],
        resources: tuple[SessionResource, ...],
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        try:
            outcome = self._execute(context, rounds, state)
        except BaseException as error:
            state.capture(error)
            outcome = state.aborted(context.session)
        report = self._finalizer.finish(outcome, state, resources)
        if state.primary is not None:
            raise state.primary
        return report

    def _execute(
        self,
        context: SessionContext,
        rounds: int | SessionDuration,
        state: ExecutionState[Transition[ObservationT, ActionT]],
    ) -> SessionOutcome[Transition[ObservationT, ActionT]]:
        duration = resolve_duration(rounds)
        scope = SessionScope(context.session)
        try:
            history = call_component(
                FailureKind.INITIALIZATION,
                lambda: self._middleware.call(
                    RuntimeStage.HISTORY_CREATE, scope, self._history_factory
                ),
            )
            tail = call_component(
                FailureKind.INITIALIZATION,
                lambda: self._middleware.call(
                    RuntimeStage.HISTORY_READ, scope, lambda: history.tail(1)
                ),
            )
            if tail:
                raise ComponentError(
                    Failure(
                        FailureKind.INITIALIZATION,
                        "a session requires a fresh empty history store",
                    )
                )
            observations = call_component(
                FailureKind.INITIALIZATION,
                lambda: self._middleware.call(
                    RuntimeStage.RESET, scope, lambda: self._environment.reset(context)
                ),
            )
            call_component(
                FailureKind.FEEDBACK, lambda: self._start(context, observations)
            )
        except ComponentError as error:
            return FailedSession(context.session, state.progress, error.failure)
        return self._play(context, duration, observations, history, state)

    def _start(
        self, context: SessionContext, observations: PlayerPair[ObservationT]
    ) -> None:
        for player in PlayerId:
            event = SessionStarted(
                context.session, player, observations.for_player(player)
            )
            for receiver in self._feedback.for_player(player):
                self._middleware.call(
                    RuntimeStage.FEEDBACK,
                    SessionScope(context.session),
                    lambda receiver=receiver, event=event: receiver.receive(event),
                )

    def _collect(
        self, decision: DecisionId, observations: PlayerPair[ObservationT]
    ) -> PlayerPair[ActionT] | CancelledDecision:
        first = self._middleware.call(
            RuntimeStage.DECISION,
            PlayerScope(decision, PlayerId.FIRST),
            lambda: self._participants.first.choose(observations.first),
        )
        if isinstance(first, CancelledDecision):
            return first
        if not isinstance(first, SelectedAction):
            raise ValueError("first participant returned an invalid decision")
        second = self._middleware.call(
            RuntimeStage.DECISION,
            PlayerScope(decision, PlayerId.SECOND),
            lambda: self._participants.second.choose(observations.second),
        )
        if isinstance(second, CancelledDecision):
            return second
        if not isinstance(second, SelectedAction):
            raise ValueError("second participant returned an invalid decision")
        return PlayerPair(first.action, second.action)

    def _play(
        self,
        context: SessionContext,
        duration: SessionDuration,
        observations: PlayerPair[ObservationT],
        history: SessionHistory[Transition[ObservationT, ActionT]],
        state: ExecutionState[Transition[ObservationT, ActionT]],
    ) -> SessionOutcome[Transition[ObservationT, ActionT]]:
        for number in duration.numbers():
            decision = DecisionId(context.session, number)
            try:
                record = self._middleware.call(
                    RuntimeStage.ROUND,
                    RoundScope(decision),
                    lambda decision=decision, observations=observations: self._round(
                        decision, observations, history, state, duration
                    ),
                    RoundCompletion[ObservationT, ActionT](),
                )
            except ComponentError as error:
                return FailedSession(context.session, state.progress, error.failure)
            if isinstance(record, CancelledDecision):
                return CancelledSession(context.session, state.progress, record.reason)
            if isinstance(record.ending, Terminated):
                return CompletedSession(
                    context.session,
                    self._recorded(state),
                    CompletionReason.ENVIRONMENT_TERMINATED,
                )
            observations = PlayerPair(
                record.players.first.after, record.players.second.after
            )
        return CompletedSession(
            context.session,
            self._recorded(state),
            CompletionReason.ROUND_BUDGET_REACHED,
        )

    @staticmethod
    def _recorded(
        state: ExecutionState[Transition[ObservationT, ActionT]],
    ) -> RecordedProgress[Transition[ObservationT, ActionT]]:
        progress = state.progress
        assert not isinstance(progress, NoProgress)  # nosec B101
        return progress

    def _round(
        self,
        decision: DecisionId,
        observations: PlayerPair[ObservationT],
        history: SessionHistory[Transition[ObservationT, ActionT]],
        state: ExecutionState[Transition[ObservationT, ActionT]],
        duration: SessionDuration,
    ) -> Transition[ObservationT, ActionT] | CancelledDecision:
        choices = call_component(
            FailureKind.PARTICIPANT, lambda: self._collect(decision, observations)
        )
        if isinstance(choices, CancelledDecision):
            return choices
        actions = JointAction(decision, choices)
        record = call_component(
            FailureKind.ENVIRONMENT,
            lambda: self._middleware.commit(
                RuntimeStage.TRANSITION,
                RoundScope(decision),
                lambda: self._environment.step(actions),
                state.commit,
            ),
        )
        boundary = duration.boundary(record.ending, round_number=decision.round_number)
        self._callbacks.publish(RoundCommitted(record))
        self._deliver(record, history, boundary)
        return record

    def _deliver(
        self,
        record: Transition[ObservationT, ActionT],
        history: SessionHistory[Transition[ObservationT, ActionT]],
        boundary: RoundBoundary,
    ) -> None:
        scope = RoundScope(record.decision)
        call_component(
            FailureKind.HISTORY,
            lambda: self._middleware.call(
                RuntimeStage.HISTORY_APPEND, scope, lambda: history.append(record)
            ),
        )
        call_component(
            FailureKind.FEEDBACK, lambda: self._round_feedback(record, boundary)
        )
        call_component(
            FailureKind.RENDERING,
            lambda: self._middleware.call(
                RuntimeStage.RENDER, scope, lambda: self._renderer.render(record)
            ),
        )

    def _round_feedback(
        self, record: Transition[ObservationT, ActionT], boundary: RoundBoundary
    ) -> None:
        for player in PlayerId:
            event = RoundCompleted(
                record.decision, player, record.players.for_player(player), boundary
            )
            for receiver in self._feedback.for_player(player):
                self._middleware.call(
                    RuntimeStage.FEEDBACK,
                    PlayerScope(record.decision, player),
                    lambda receiver=receiver, event=event: receiver.receive(event),
                )
