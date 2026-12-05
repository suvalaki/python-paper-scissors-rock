"""Continuous sessions preserve one lifecycle and explicitly bounded retention."""

from dataclasses import replace
from itertools import islice
from typing import override
from uuid import UUID

import pytest

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.choices import ChoiceCatalogue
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
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Continuing, Terminated, Transition
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.retained import RetainedHistory
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[int]
type Record = Transition[Observation, int]


class CancelAfter:
    def __init__(self, rounds: int) -> None:
        self.rounds = rounds

    def choose(self, observation: Observation, /) -> Decision[int]:
        if observation.state.completed_rounds == self.rounds:
            return CancelledDecision(CancellationReason.REQUESTED)
        return SelectedAction(0)


class FeedbackLog:
    def __init__(self) -> None:
        self.events: list[PolicyFeedback[Observation, int]] = []

    def receive(self, event: PolicyFeedback[Observation, int], /) -> None:
        self.events.append(event)


class TerminalEnvironment(MatrixEnvironment[int]):
    @override
    def step(self, actions: JointAction[int], /) -> Record:
        return replace(super().step(actions), ending=Terminated())


def environment() -> MatrixEnvironment[int]:
    specification = MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),))
    return MatrixEnvironment(ZeroSumMatrixRules(specification))


def test_durations_preserve_cutoff_and_true_termination() -> None:
    fixed = FixedRounds(2)
    assert tuple(fixed.numbers()) == (1, 2)
    assert isinstance(fixed.boundary(Continuing(), round_number=1), Continuing)
    assert isinstance(fixed.boundary(Continuing(), round_number=2), RoundLimitReached)
    assert isinstance(fixed.boundary(Terminated(), round_number=2), Terminated)
    continuous = UntilExit()
    assert tuple(islice(continuous.numbers(), 3)) == (1, 2, 3)
    assert isinstance(continuous.boundary(Continuing(), round_number=1000), Continuing)
    assert isinstance(continuous.boundary(Terminated(), round_number=1), Terminated)
    with pytest.raises(ValueError):
        FixedRounds(0)


def test_continuous_run_uses_one_lifecycle_and_retains_a_declared_window() -> None:
    env, store, log = environment(), RetainedHistory[Record](7), FeedbackLog()
    context = SessionContext(SessionId(UUID(int=44)))
    plan = SessionPlan[MatrixState[int], Observation, int](
        context,
        UntilExit(),
        env,
        PlayerPair(CancelAfter(500), CancelAfter(500)),
        lambda: store,
        NullRenderer[RuntimeEvent[Observation, int]](),
        PlayerPair((log,), ()),
    )
    report = plan.run()
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 500
    assert env.state.context.session == context.session
    window = store.window()
    assert (window.start_ordinal, window.total_records, len(window.records)) == (
        493,
        500,
        7,
    )
    assert store.tail(2) == window.records[-2:]
    assert store.tail(0) == ()
    assert not hasattr(store, "snapshot")
    assert sum(isinstance(event, SessionStarted) for event in log.events) == 1
    assert sum(isinstance(event, SessionFinished) for event in log.events) == 1
    completed = tuple(
        event for event in log.events if isinstance(event, RoundCompleted)
    )
    assert len(completed) == 500
    assert all(isinstance(event.boundary, Continuing) for event in completed)


def test_until_exit_respects_real_environment_termination() -> None:
    spec = MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),))
    env = TerminalEnvironment(ZeroSumMatrixRules(spec))
    plan = SessionPlan[MatrixState[int], Observation, int](
        SessionContext(SessionId(UUID(int=45))),
        UntilExit(),
        env,
        PlayerPair(CancelAfter(10), CancelAfter(10)),
        lambda: RetainedHistory[Record](2),
        NullRenderer[RuntimeEvent[Observation, int]](),
        PlayerPair((), ()),
    )
    report = plan.run()
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.reason is CompletionReason.ENVIRONMENT_TERMINATED
    assert report.outcome.progress.completed_rounds == 1
