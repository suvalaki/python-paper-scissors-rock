"""Attempt every terminal notification and close, preserving the first control failure."""

from collections.abc import Callable

from game_engine.callbacks.events import (
    RuntimeCallbackEvent,
)
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.contracts.middleware.models import (
    RuntimeStage,
    SessionScope,
)
from game_engine.contracts.rendering.base import Renderer
from game_engine.domain.feedback import (
    PolicyFeedback,
    SessionEndReason,
    SessionFinished,
)
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    CompletionReason,
    FailureKind,
    SessionOutcome,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition
from game_engine.runtime.operations import ComponentError, call_component
from game_engine.runtime.results import RunReport, RuntimeEvent
from game_engine.runtime.state import ExecutionState


class SessionFinalizer[ObservationT, ActionT]:
    def __init__(
        self,
        middleware: OperationMiddleware[RuntimeStage],
        callbacks: Callbacks[RuntimeCallbackEvent[ObservationT, ActionT]],
        renderer: Renderer[RuntimeEvent[ObservationT, ActionT]],
        feedback: PlayerPair[
            tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
        ],
    ) -> None:
        self._middleware, self._callbacks = middleware, callbacks
        self._renderer, self._feedback = renderer, feedback

    def finish(
        self,
        outcome: SessionOutcome[Transition[ObservationT, ActionT]],
        state: ExecutionState[Transition[ObservationT, ActionT]],
        resources: tuple[SessionResource, ...],
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        scope = SessionScope(outcome.session)
        try:
            self._notify(outcome, state, scope)
            self._attempt(
                FailureKind.RENDERING,
                RuntimeStage.RENDER,
                scope,
                lambda: self._renderer.render(outcome),
                state,
            )
        finally:
            for resource in reversed(resources):
                if id(resource) not in state.closed:
                    state.closed.add(id(resource))
                    self._attempt(
                        FailureKind.CLEANUP,
                        RuntimeStage.CLEANUP,
                        scope,
                        resource.close,
                        state,
                    )
        report = RunReport(
            outcome, tuple(state.diagnostics), self._callbacks.diagnostics()
        )
        state.report = report
        return report

    def _attempt(
        self,
        kind: FailureKind,
        stage: RuntimeStage,
        scope: SessionScope,
        operation: Callable[[], None],
        state: ExecutionState[Transition[ObservationT, ActionT]],
    ) -> None:
        try:
            call_component(
                kind, lambda: self._middleware.teardown(stage, scope, operation)
            )
        except ComponentError as error:
            state.diagnostics.append(error.failure)
        except BaseException as error:
            state.capture(error)

    def _notify(
        self,
        outcome: SessionOutcome[Transition[ObservationT, ActionT]],
        state: ExecutionState[Transition[ObservationT, ActionT]],
        scope: SessionScope,
    ) -> None:
        for player in PlayerId:
            event = SessionFinished(
                outcome.session,
                player,
                outcome.progress.completed_rounds,
                self._end_reason(outcome),
            )
            for receiver in self._feedback.for_player(player):
                self._attempt(
                    FailureKind.FEEDBACK,
                    RuntimeStage.FEEDBACK,
                    scope,
                    lambda receiver=receiver, event=event: receiver.receive(event),
                    state,
                )

    @staticmethod
    def _end_reason(
        outcome: SessionOutcome[Transition[ObservationT, ActionT]],
    ) -> SessionEndReason:
        if isinstance(outcome, CompletedSession):
            if outcome.reason is CompletionReason.ENVIRONMENT_TERMINATED:
                return SessionEndReason.ENVIRONMENT_TERMINATED
            return SessionEndReason.ROUND_BUDGET_REACHED
        if isinstance(outcome, CancelledSession):
            return SessionEndReason.CANCELLED
        return SessionEndReason.FAILED
