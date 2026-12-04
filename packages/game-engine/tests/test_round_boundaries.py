"""Committed feedback carries factual boundaries before required delivery."""

from dataclasses import replace
from typing import override
from uuid import UUID

import pytest

from game_engine.domain.boundaries import RoundLimitReached, classify_round_boundary
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    Decision,
    JointAction,
    SelectedAction,
)
from game_engine.domain.feedback import PolicyFeedback, RoundCompleted, SessionFinished
from game_engine.domain.identities import PlayerId, SessionContext, SessionId
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    FailedSession,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Continuing, Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.runner import MatchRuntime

type View = MatrixObservation[int]
type Record = Transition[View, int]
type Feedback = PolicyFeedback[View, int]


class Participant:
    def choose(self, observation: View, /) -> Decision[int]:
        return SelectedAction(0)


class CancelOnSecond:
    def choose(self, observation: View, /) -> Decision[int]:
        if observation.state.completed_rounds:
            return CancelledDecision(CancellationReason.REQUESTED)
        return SelectedAction(0)


class Log:
    def __init__(self) -> None:
        self.events: list[Feedback] = []

    def receive(self, feedback: Feedback, /) -> None:
        self.events.append(feedback)

    @property
    def rounds(self) -> tuple[RoundCompleted[View, int], ...]:
        return tuple(
            event for event in self.events if isinstance(event, RoundCompleted)
        )


class FailingReceiver(Log):
    @override
    def receive(self, feedback: Feedback, /) -> None:
        super().receive(feedback)
        if isinstance(feedback, RoundCompleted):
            raise OSError("delivery interrupted")


class FailingHistory(InMemoryHistory[Record]):
    @override
    def append(self, record: Record, /) -> None:
        raise OSError("history unavailable")


class FailingRenderer:
    def render(self, event: RuntimeEvent[View, int], /) -> None:
        if isinstance(event, Transition):
            raise OSError("display failed")


class FailingCleanup:
    def close(self) -> None:
        raise OSError("cleanup failed")


class TerminalEnvironment(MatrixEnvironment[int]):
    @override
    def step(self, actions: JointAction[int], /) -> Record:
        return replace(super().step(actions), ending=Terminated())


def environment() -> MatrixEnvironment[int]:
    specification = MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),))
    return MatrixEnvironment(ZeroSumMatrixRules(specification))


def context() -> SessionContext:
    return SessionContext(SessionId(UUID(int=31)))


def test_round_budget_boundary_is_delivered_once_to_both_players_without_rewriting_history() -> (
    None
):
    env, store, left, right = environment(), InMemoryHistory[Record](), Log(), Log()
    report = MatchRuntime[MatrixState[int], View, int](
        env,
        PlayerPair(Participant(), Participant()),
        lambda: store,
        NullRenderer[RuntimeEvent[View, int]](),
        PlayerPair((left,), (right,)),
    ).run(context(), 3)
    assert isinstance(report.outcome, CompletedSession)
    for player, log in ((PlayerId.FIRST, left), (PlayerId.SECOND, right)):
        assert len(log.rounds) == 3
        assert all(isinstance(event.boundary, Continuing) for event in log.rounds[:2])
        last = log.rounds[-1]
        assert isinstance(last.boundary, RoundLimitReached)
        assert last.player is player
        assert last.transition.after == env.observe(player)
        assert last.transition.after.state.completed_rounds == 3
        assert sum(isinstance(event, SessionFinished) for event in log.events) == 1
    assert all(isinstance(record.ending, Continuing) for record in store.snapshot())
    assert left.rounds[-1].boundary is right.rounds[-1].boundary
    assert left.rounds[-1].transition is store.tail(1)[0].players.first


@pytest.mark.parametrize("budget", [1, 3])
def test_true_environment_termination_wins_even_at_the_cutoff(budget: int) -> None:
    env = TerminalEnvironment(
        ZeroSumMatrixRules(MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),)))
    )
    log = Log()
    report = MatchRuntime(
        env,
        PlayerPair(Participant(), Participant()),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[View, int]](),
        PlayerPair((log,), ()),
    ).run(context(), budget)
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.progress.completed_rounds == 1
    assert len(log.rounds) == 1
    assert isinstance(log.rounds[0].boundary, Terminated)
    assert log.rounds[0].transition.after.state.completed_rounds == 1


def test_later_render_failure_does_not_rewrite_delivered_cutoff_or_replay_feedback() -> (
    None
):
    env, log = environment(), Log()
    report = MatchRuntime(
        env,
        PlayerPair(Participant(), Participant()),
        InMemoryHistory[Record],
        FailingRenderer(),
        PlayerPair((log,), ()),
    ).run(context(), 1)
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.progress.completed_rounds == 1
    assert len(log.rounds) == 1
    assert isinstance(log.rounds[0].boundary, RoundLimitReached)
    assert log.rounds[0].transition.after.state is env.state


def test_history_or_receiver_failure_keeps_commit_without_inventing_missing_delivery() -> (
    None
):
    for history in (FailingHistory(), InMemoryHistory[Record]()):
        env, first, second = environment(), FailingReceiver(), Log()
        report = MatchRuntime(
            env,
            PlayerPair(Participant(), Participant()),
            lambda history=history: history,
            NullRenderer[RuntimeEvent[View, int]](),
            PlayerPair((first,), (second,)),
        ).run(context(), 1)
        assert isinstance(report.outcome, FailedSession)
        assert (
            report.outcome.progress.completed_rounds == env.state.completed_rounds == 1
        )
        assert len(first.rounds) == (0 if isinstance(history, FailingHistory) else 1)
        assert not second.rounds
        if first.rounds:
            assert isinstance(first.rounds[0].boundary, RoundLimitReached)
        assert any(isinstance(event, SessionFinished) for event in second.events)


def test_cleanup_failure_and_reuse_do_not_repeat_a_final_update_or_reset_final_view() -> (
    None
):
    env, log = environment(), Log()
    runtime = MatchRuntime(
        env,
        PlayerPair(Participant(), Participant()),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[View, int]](),
        PlayerPair((log,), ()),
        resources=(FailingCleanup(),),
    )
    report = runtime.run(context(), 1)
    assert isinstance(report.outcome, CompletedSession)
    assert report.diagnostics and len(log.rounds) == 1
    final = log.rounds[0].transition.after
    # A new driver can reset the same environment; prior feedback remains immutable.
    next_run = MatchRuntime(
        env,
        PlayerPair(Participant(), Participant()),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[View, int]](),
    ).run(context(), 2)
    assert isinstance(next_run.outcome, CompletedSession)
    assert final.state.completed_rounds == 1
    assert len(log.rounds) == 1


def test_cancellation_before_next_commit_has_no_synthetic_cutoff_sample() -> None:
    log = Log()
    report = MatchRuntime(
        environment(),
        PlayerPair(CancelOnSecond(), Participant()),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[View, int]](),
        PlayerPair((log,), ()),
    ).run(context(), 3)
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 1
    assert len(log.rounds) == 1
    assert isinstance(log.rounds[0].boundary, Continuing)


def test_factual_classifier_rejects_invalid_budget_and_round_numbers() -> None:
    for number, limit in ((0, 1), (1, 0), (2, 1), (True, 2), (1, True)):
        with pytest.raises(ValueError):
            classify_round_boundary(
                Continuing(), round_number=number, round_limit=limit
            )
