"""Public match behaviour, information boundaries, and failure preservation."""

from dataclasses import replace
from typing import override
from uuid import UUID

import pytest

from game_engine.contracts.participants.base import Participant
from game_engine.domain.choices import ChoiceId
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    Decision,
    JointAction,
    SelectedAction,
)
from game_engine.domain.feedback import (
    PolicyFeedback,
    RoundCompleted,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    CompletionReason,
    FailedSession,
    FailureKind,
    NoProgress,
    RecordedProgress,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.runner import MatchRuntime

type Observation = MatrixObservation[ChoiceId]
type Record = Transition[Observation, ChoiceId]
type Feedback = PolicyFeedback[Observation, ChoiceId]
type Event = RuntimeEvent[Observation, ChoiceId]


class ScriptedParticipant(Participant[Observation, ChoiceId]):
    def __init__(self, decisions: tuple[Decision[ChoiceId], ...]) -> None:
        self.decisions = decisions
        self.observations: list[Observation] = []

    @override
    def choose(self, observation: Observation, /) -> Decision[ChoiceId]:
        self.observations.append(observation)
        return self.decisions[observation.state.completed_rounds]


class FailingParticipant(Participant[Observation, ChoiceId]):
    def __init__(self, message: str = "decision failed") -> None:
        self.message = message

    @override
    def choose(self, observation: Observation, /) -> Decision[ChoiceId]:
        raise RuntimeError(self.message)


class ResourceLog:
    def __init__(self) -> None:
        self.calls: list[None] = []

    def close(self) -> None:
        self.calls.append(None)


class FeedbackLog:
    def __init__(self) -> None:
        self.events: list[Feedback] = []

    def receive(self, feedback: Feedback, /) -> None:
        self.events.append(feedback)


class FailingRoundFeedback(FeedbackLog):
    @override
    def receive(self, feedback: Feedback, /) -> None:
        super().receive(feedback)
        if isinstance(feedback, RoundCompleted):
            raise RuntimeError("round feedback failed")


class FailingStartFeedback(FeedbackLog):
    @override
    def receive(self, feedback: Feedback, /) -> None:
        if isinstance(feedback, SessionStarted):
            raise RuntimeError("start feedback failed")
        super().receive(feedback)


class FailingFinishFeedback(FeedbackLog):
    @override
    def receive(self, feedback: Feedback, /) -> None:
        if isinstance(feedback, SessionFinished):
            raise RuntimeError("final feedback failed")
        super().receive(feedback)


class FailingHistory(InMemoryHistory[Record]):
    @override
    def append(self, record: Record, /) -> None:
        raise OSError("recording failed")


class FailingRenderer:
    def render(self, event: Event, /) -> None:
        raise OSError("output failed")


class FailingResource:
    def close(self) -> None:
        raise OSError("cleanup failed")


class TerminalEnvironment(MatrixEnvironment[ChoiceId]):
    @override
    def step(self, actions: JointAction[ChoiceId], /) -> Record:
        return replace(super().step(actions), ending=Terminated())


@pytest.fixture
def environment(
    matrix_specification: MatrixSpecification[ChoiceId],
) -> MatrixEnvironment[ChoiceId]:
    return MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))


@pytest.mark.parametrize("rounds", [1, 4, 31])
def test_exact_rounds_hidden_pending_actions_and_feedback(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
    rounds: int,
) -> None:
    first = ScriptedParticipant((SelectedAction(ChoiceId(0)),) * rounds)
    second = ScriptedParticipant((SelectedAction(ChoiceId(2)),) * rounds)
    store = InMemoryHistory[Record]()
    first_log, second_log = FeedbackLog(), FeedbackLog()
    runtime = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(first, second),
        lambda: store,
        NullRenderer[Event](),
        PlayerPair((first_log,), (second_log,)),
    )
    report = runtime.run(SessionContext(session_id), rounds)
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.reason is CompletionReason.ROUND_BUDGET_REACHED
    assert report.outcome.progress.completed_rounds == rounds
    assert report.outcome.progress.last_record is store.tail(1)[0]
    assert report.diagnostics == ()
    assert environment.state.scores.first.value == rounds
    assert tuple(record.decision.round_number for record in store.snapshot()) == tuple(
        range(1, rounds + 1)
    )
    for i, (left, right) in enumerate(
        zip(first.observations, second.observations, strict=True)
    ):
        assert left.state is right.state
        assert left.state.completed_rounds == i
        assert left.state.latest is None if i == 0 else left.state.latest is not None
    for log in (first_log, second_log):
        assert isinstance(log.events[0], SessionStarted)
        assert isinstance(log.events[-1], SessionFinished)
        assert len(log.events) == rounds + 2
    revealed = first_log.events[1]
    assert isinstance(revealed, RoundCompleted)
    assert revealed.transition.action == ChoiceId(0)
    assert not hasattr(revealed, "players")


@pytest.mark.parametrize("prior", [0, 2])
@pytest.mark.parametrize("cancel_first", [False, True])
def test_cancellation_never_commits_pending_choice(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
    prior: int,
    cancel_first: bool,
) -> None:
    scripted = ScriptedParticipant(
        (SelectedAction(ChoiceId(0)),) * prior
        + (CancelledDecision(CancellationReason.INPUT_CLOSED),)
    )
    other = ScriptedParticipant((SelectedAction(ChoiceId(2)),) * 5)
    participants: PlayerPair[Participant[Observation, ChoiceId]] = (
        PlayerPair(scripted, other) if cancel_first else PlayerPair(other, scripted)
    )
    store = InMemoryHistory[Record]()
    report = MatchRuntime(
        environment, participants, lambda: store, NullRenderer[Event]()
    ).run(SessionContext(session_id), 5)
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == prior
    assert environment.state.completed_rounds == prior
    assert len(store.snapshot()) == prior
    assert len(other.observations) == prior + (not cancel_first)


def test_fresh_histories_and_environment_each_session(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    stores: list[InMemoryHistory[Record]] = []

    def factory() -> InMemoryHistory[Record]:
        store = InMemoryHistory[Record]()
        stores.append(store)
        return store

    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),) * 2)
    runtime = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        factory,
        NullRenderer[Event](),
    )
    runtime.run(SessionContext(session_id), 2)
    runtime.run(SessionContext(SessionId(UUID(int=2))), 1)
    assert [len(store.snapshot()) for store in stores] == [2, 1]
    assert stores[0].snapshot()[0].decision.session == session_id
    assert environment.state.completed_rounds == 1


def test_history_failure_retains_committed_record(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),) * 3)
    store = FailingHistory()
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        lambda: store,
        NullRenderer[Event](),
    ).run(SessionContext(session_id), 3)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.HISTORY
    assert isinstance(report.outcome.progress, RecordedProgress)
    assert report.outcome.progress.last_record.decision.round_number == 1
    assert environment.state.completed_rounds == 1
    assert store.snapshot() == ()


def test_invalid_action_is_explicit_failure(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(99)),))
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[Event](),
    ).run(SessionContext(session_id), 2)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.INVALID_ACTION
    assert isinstance(report.outcome.progress, NoProgress)
    assert environment.state.completed_rounds == 0


@pytest.mark.parametrize("message", ["decision failed", "", "   ", "\n\t"])
def test_participant_exception_is_explicit_failure(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
    message: str,
) -> None:
    participant = FailingParticipant(message)
    resource = ResourceLog()
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[Event](),
        resources=(resource,),
    ).run(SessionContext(session_id), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.PARTICIPANT
    assert environment.state.completed_rounds == 0
    assert resource.calls == [None]
    assert report.outcome.failure.message.strip()


def test_feedback_failure_keeps_progress_and_finishes_other_receiver(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),))
    other = FeedbackLog()
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[Event](),
        PlayerPair((FailingRoundFeedback(),), (other,)),
    ).run(SessionContext(session_id), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.FEEDBACK
    assert report.outcome.progress.completed_rounds == 1
    assert isinstance(other.events[-1], SessionFinished)


def test_rendering_and_cleanup_failures_do_not_erase_original_outcome(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),))
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        FailingRenderer(),
        PlayerPair((FailingFinishFeedback(),), ()),
        (FailingResource(),),
    ).run(SessionContext(session_id), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.RENDERING
    assert report.outcome.progress.completed_rounds == 1
    assert [failure.kind for failure in report.diagnostics] == [
        FailureKind.FEEDBACK,
        FailureKind.RENDERING,
        FailureKind.CLEANUP,
    ]


def test_natural_termination_is_distinct_from_budget(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    environment = TerminalEnvironment(ZeroSumMatrixRules(matrix_specification))
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),))
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[Event](),
    ).run(SessionContext(session_id), 10)
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.reason is CompletionReason.ENVIRONMENT_TERMINATED
    assert report.outcome.progress.completed_rounds == 1


def test_stale_history_is_an_initialization_failure(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),))
    store = InMemoryHistory[Record]()
    runtime = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        lambda: store,
        NullRenderer[Event](),
    )
    runtime.run(SessionContext(session_id), 1)
    report = runtime.run(SessionContext(session_id), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.INITIALIZATION
    assert report.outcome.progress.completed_rounds == 0
    assert len(store.snapshot()) == 1


def test_start_feedback_failure_prevents_decisions(
    environment: MatrixEnvironment[ChoiceId],
    session_id: SessionId,
) -> None:
    participant = ScriptedParticipant((SelectedAction(ChoiceId(0)),))
    report = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[Event](),
        PlayerPair((FailingStartFeedback(),), ()),
    ).run(SessionContext(session_id), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.failure.kind is FailureKind.FEEDBACK
    assert participant.observations == []
