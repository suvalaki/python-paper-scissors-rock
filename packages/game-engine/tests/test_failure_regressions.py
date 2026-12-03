"""Reproduce audited failure boundaries before changing runtime semantics."""

import asyncio
from typing import override

import pytest

from game_engine.contracts.participants.base import Participant
from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.decisions import SelectedAction
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation, Timing
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.runner import MatchRuntime
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[ChoiceId]
type Record = Transition[Observation, ChoiceId]


class FixedParticipant(Participant[Observation, ChoiceId]):
    @override
    def choose(self, observation: Observation, /) -> SelectedAction[ChoiceId]:
        return SelectedAction(ChoiceId(0))


class RaisingParticipant(Participant[Observation, ChoiceId]):
    def __init__(self, error: BaseException) -> None:
        self.error = error

    @override
    def choose(self, observation: Observation, /) -> SelectedAction[ChoiceId]:
        raise self.error


class CloseLog:
    def __init__(self, name: str, calls: list[str]) -> None:
        self.name, self.calls = name, calls

    def close(self) -> None:
        self.calls.append(self.name)


class FailedTransitionMetrics:
    def record(self, sample: Timing, /) -> None:
        if sample.operation is Operation.TRANSITION:
            raise OSError("metrics unavailable")


class FailedMetrics:
    def record(self, sample: Timing, /) -> None:
        raise OSError("metrics unavailable")


def test_observer_failure_cannot_erase_committed_progress(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    environment = MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))
    store = InMemoryHistory[Record]()
    participant = FixedParticipant()
    plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId](
        SessionContext(session_id),
        1,
        environment,
        PlayerPair(participant, participant),
        lambda: store,
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        PlayerPair((), ()),
    )
    report = MeasuredSession(
        plan,
        OperationTimer(SystemClock(), FailedTransitionMetrics()),
        PlayerPair(Operation.POLICY_DECISION, Operation.POLICY_DECISION),
    ).run()
    assert isinstance(report.outcome, CompletedSession)
    assert (
        report.outcome.progress.completed_rounds
        == environment.state.completed_rounds
        == 1
    )
    assert len(store.snapshot()) == 1


def test_telemetry_error_cannot_replace_original_exception() -> None:
    original = ValueError("operation failure")

    def fail() -> None:
        raise original

    with pytest.raises(ValueError) as caught:
        OperationTimer(SystemClock(), FailedMetrics()).measure(Operation.RENDER, fail)
    assert caught.value is original


@pytest.mark.parametrize(
    "error", [KeyboardInterrupt(), SystemExit(7), asyncio.CancelledError()]
)
def test_process_control_always_closes_owned_resources(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
    error: BaseException,
) -> None:
    calls: list[str] = []
    environment = MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))
    participant = RaisingParticipant(error)
    runtime = MatchRuntime[MatrixState[ChoiceId], Observation, ChoiceId](
        environment,
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        resources=(CloseLog("first", calls), CloseLog("second", calls)),
    )
    with pytest.raises(type(error)) as caught:
        runtime.run(SessionContext(session_id), 1)
    assert caught.value is error
    assert calls == ["second", "first"]


@pytest.mark.parametrize("tolerance", [0.0, 0.1])
def test_integral_symmetry_does_not_round_through_float(tolerance: float) -> None:
    n = 2**53
    with pytest.raises(ValueError, match="swapping"):
        MatrixSpecification(
            ChoiceCatalogue((ChoiceId(0), ChoiceId(1))),
            ((0, n), (-n - 1, 0)),
            tolerance,
        )
