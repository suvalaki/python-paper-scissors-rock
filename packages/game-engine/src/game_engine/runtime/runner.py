"""Coordinate simultaneous-information decisions and ordered result delivery."""

from collections.abc import Callable

from game_engine.contracts.environments.base import Environment
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.history.base import HistoryStore
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.rendering.base import Renderer
from game_engine.domain.decisions import CancelledDecision, JointAction, SelectedAction
from game_engine.domain.feedback import (
    PolicyFeedback,
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import DecisionId, PlayerId, SessionContext
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    CompletionReason,
    FailedSession,
    Failure,
    FailureKind,
    NoProgress,
    Progress,
    RecordedProgress,
    SessionOutcome,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Terminated, Transition
from game_engine.domain.validation import require_count
from game_engine.runtime.operations import ComponentError, call_component
from game_engine.runtime.results import RunReport, RuntimeEvent


class MatchRuntime[StateT, ObservationT, ActionT]:
    """One driver advances the environment; registered receivers are required."""

    def __init__(
        self,
        environment: Environment[StateT, ObservationT, ActionT],
        participants: PlayerPair[Participant[ObservationT, ActionT]],
        history_factory: Callable[[], HistoryStore[Transition[ObservationT, ActionT]]],
        renderer: Renderer[RuntimeEvent[ObservationT, ActionT]],
        feedback: PlayerPair[
            tuple[FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]], ...]
        ]
        | None = None,
        resources: tuple[SessionResource, ...] = (),
    ) -> None:
        self._environment = environment
        self._participants = participants
        self._history_factory = history_factory
        self._renderer = renderer
        self._feedback = PlayerPair((), ()) if feedback is None else feedback
        self._resources = resources

    def run(
        self, context: SessionContext, rounds: int
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        require_count(rounds, minimum=1, name="round budget")
        try:
            history = call_component(FailureKind.INITIALIZATION, self._fresh_history)
            observations = call_component(
                FailureKind.INITIALIZATION, lambda: self._environment.reset(context)
            )
            call_component(
                FailureKind.FEEDBACK, lambda: self._start(context, observations)
            )
        except ComponentError as exc:
            outcome: SessionOutcome[Transition[ObservationT, ActionT]] = FailedSession(
                context.session, NoProgress(), exc.failure
            )
        else:
            outcome = self._play(context, rounds, observations, history)
        return self._finalize(outcome)

    def _fresh_history(self) -> HistoryStore[Transition[ObservationT, ActionT]]:
        history = self._history_factory()
        if history.tail(1):
            raise ValueError("a session requires a fresh empty history store")
        return history

    def _start(
        self, context: SessionContext, observations: PlayerPair[ObservationT]
    ) -> None:
        for player in PlayerId:
            for receiver in self._feedback.for_player(player):
                receiver.receive(
                    SessionStarted(
                        context.session, player, observations.for_player(player)
                    )
                )

    def _collect(
        self, observations: PlayerPair[ObservationT]
    ) -> PlayerPair[ActionT] | CancelledDecision:
        first = self._participants.first.choose(observations.first)
        if isinstance(first, CancelledDecision):
            return first
        if not isinstance(first, SelectedAction):
            raise ValueError("first participant returned an invalid decision")
        second = self._participants.second.choose(observations.second)
        if isinstance(second, CancelledDecision):
            return second
        if not isinstance(second, SelectedAction):
            raise ValueError("second participant returned an invalid decision")
        return PlayerPair(first.action, second.action)

    def _play(
        self,
        context: SessionContext,
        rounds: int,
        observations: PlayerPair[ObservationT],
        history: HistoryStore[Transition[ObservationT, ActionT]],
    ) -> SessionOutcome[Transition[ObservationT, ActionT]]:
        progress: Progress[Transition[ObservationT, ActionT]] = NoProgress()
        for number in range(1, rounds + 1):
            try:
                choices = call_component(
                    FailureKind.PARTICIPANT,
                    lambda observations=observations: self._collect(observations),
                )
                if isinstance(choices, CancelledDecision):
                    return CancelledSession(context.session, progress, choices.reason)
                actions = JointAction(DecisionId(context.session, number), choices)
                record = call_component(
                    FailureKind.ENVIRONMENT,
                    lambda actions=actions: self._environment.step(actions),
                )
                progress = RecordedProgress(number, record)
                self._deliver(record, history)
            except ComponentError as exc:
                return FailedSession(context.session, progress, exc.failure)
            if isinstance(record.ending, Terminated):
                return CompletedSession(
                    context.session, progress, CompletionReason.ENVIRONMENT_TERMINATED
                )
            observations = PlayerPair(
                record.players.first.after, record.players.second.after
            )
        # The positive round budget guarantees non-empty progress here.
        assert isinstance(progress, RecordedProgress)  # nosec B101
        return CompletedSession(
            context.session, progress, CompletionReason.ROUND_BUDGET_REACHED
        )

    def _deliver(
        self,
        record: Transition[ObservationT, ActionT],
        history: HistoryStore[Transition[ObservationT, ActionT]],
    ) -> None:
        call_component(FailureKind.HISTORY, lambda: history.append(record))
        call_component(FailureKind.FEEDBACK, lambda: self._round_feedback(record))
        call_component(FailureKind.RENDERING, lambda: self._renderer.render(record))

    def _round_feedback(self, record: Transition[ObservationT, ActionT]) -> None:
        for player in PlayerId:
            event = RoundCompleted(
                record.decision, player, record.players.for_player(player)
            )
            for receiver in self._feedback.for_player(player):
                receiver.receive(event)

    def _finalize(
        self, outcome: SessionOutcome[Transition[ObservationT, ActionT]]
    ) -> RunReport[Transition[ObservationT, ActionT]]:
        diagnostics: list[Failure] = []
        reason = self._end_reason(outcome)
        for player in PlayerId:
            event = SessionFinished(
                outcome.session, player, outcome.progress.completed_rounds, reason
            )
            for receiver in self._feedback.for_player(player):
                self._finish_operation(
                    FailureKind.FEEDBACK,
                    lambda receiver=receiver, event=event: receiver.receive(event),
                    diagnostics,
                )
        self._finish_operation(
            FailureKind.RENDERING, lambda: self._renderer.render(outcome), diagnostics
        )
        for resource in reversed(self._resources):
            self._finish_operation(FailureKind.CLEANUP, resource.close, diagnostics)
        return RunReport(outcome, tuple(diagnostics))

    @staticmethod
    def _finish_operation(
        kind: FailureKind, operation: Callable[[], None], diagnostics: list[Failure]
    ) -> None:
        try:
            call_component(kind, operation)
        except ComponentError as exc:
            diagnostics.append(exc.failure)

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
