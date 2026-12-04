"""Adaptive and frozen SARSA behavior through real game lifecycle delivery."""

from dataclasses import replace
from typing import assert_type

import pytest
from tabular_policy_tests.support import SPEC, BrokenHistory, CancelParticipant, play

from game_engine.domain.feedback import RoundCompleted
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    FailedSession,
)
from policy_support.tabular.data import TableData
from policy_support.tabular.identities import StateId
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import LearningParameters
from sarsa_policy.builder import SarsaPolicyBuilder
from sarsa_policy.frozen import FrozenSarsaPolicy
from skrl_policy_support.snapshots import BackendSnapshot


@pytest.mark.parametrize("player", list(PlayerId))
@pytest.mark.parametrize("history", [0, 1, 2])
def test_retained_learning_with_fresh_history_and_frozen_immutability(
    player: PlayerId, history: int
) -> None:
    policy = SarsaPolicyBuilder[str](
        TablePolicyOptions(history=history), LearningParameters(0.25, 0.5), 17
    ).build(SPEC.catalogue)
    report, _ = play(policy, player)
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    snapshot = policy.snapshot()
    assert_type(snapshot, BackendSnapshot[str])
    assert snapshot.updates == 4
    assert snapshot.table.metadata.player is player
    second, events = play(policy, player, rounds=3)
    assert isinstance(second.outcome, CompletedSession), second.diagnostics
    assert policy.snapshot().updates == 7
    first = next(event for event in events.events if isinstance(event, RoundCompleted))
    assert first.transition.before.state.completed_rounds == 0
    frozen = policy.frozen()
    original = frozen.table
    with pytest.raises(AttributeError):
        object.__setattr__(frozen, "table", original)
    result, _ = play(frozen, player)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert frozen.table is original and frozen.table == policy.snapshot().table
    policy.reset_learned()
    assert policy.snapshot().updates == 0
    assert not any(value for row in policy.snapshot().table.values for value in row)


def test_seed_reproducibility_and_repeated_decision_without_forced_opening() -> None:
    traces = []
    for _ in range(2):
        policy = SarsaPolicyBuilder[str](
            parameters=LearningParameters(0.1, 1), seed=17
        ).build(SPEC.catalogue)
        result, events = play(policy, rounds=8)
        assert isinstance(result.outcome, CompletedSession)
        traces.append(
            [
                event.transition.action
                for event in events.events
                if isinstance(event, RoundCompleted)
            ]
        )
    assert traces[0] == traces[1]
    assert traces[0][0] == "right"


def test_lost_feedback_quarantines_until_explicit_reset_and_cancellation_does_not_update() -> (
    None
):
    policy = SarsaPolicyBuilder[str](seed=17).build(SPEC.catalogue)
    cancelled, _ = play(policy, opponent=CancelParticipant())
    assert isinstance(cancelled.outcome, CancelledSession)
    assert policy.snapshot().updates == 0
    failed, _ = play(policy, history_type=BrokenHistory)
    assert (
        isinstance(failed.outcome, FailedSession)
        and failed.outcome.progress.completed_rounds == 1
    )
    with pytest.raises(RuntimeError):
        policy.snapshot()
    denied, _ = play(policy)
    assert (
        isinstance(denied.outcome, FailedSession)
        and denied.outcome.progress.completed_rounds == 0
    )
    policy.reset_learned()
    healthy, _ = play(policy)
    assert isinstance(healthy.outcome, CompletedSession), healthy.diagnostics
    assert policy.snapshot().updates == 4


def test_restore_new_policy_is_compatible_and_duplicate_feedback_cannot_learn_twice() -> (
    None
):
    builder = SarsaPolicyBuilder[str](seed=17)
    policy = builder.build(SPEC.catalogue)
    with pytest.raises(RuntimeError):
        policy.snapshot()
    report, events = play(policy)
    assert isinstance(report.outcome, CompletedSession)
    saved = policy.snapshot()
    repeated = next(
        event for event in events.events if isinstance(event, RoundCompleted)
    )
    with pytest.raises(ValueError):
        policy.receive(repeated)
    assert policy.snapshot() == saved
    restored = builder.build(SPEC.catalogue)
    restored.restore(saved)
    assert restored.snapshot() == saved
    play(policy)
    play(restored)
    assert restored.snapshot() == policy.snapshot()


def test_frozen_greedy_ties_and_player_compatibility() -> None:
    policy = SarsaPolicyBuilder[str](seed=17).build(SPEC.catalogue)
    play(policy)
    data = policy.snapshot().table
    zeros = tuple(tuple(0.0 for _ in row) for row in data.values)
    table = TableData(data.metadata, zeros, data.visits)
    frozen = FrozenSarsaPolicy(table)
    result, events = play(frozen)
    assert isinstance(result.outcome, CompletedSession)
    assert all(
        event.transition.action == "left"
        for event in events.events
        if isinstance(event, RoundCompleted)
    )
    mismatched, _ = play(frozen, PlayerId.FIRST)
    assert isinstance(mismatched.outcome, FailedSession)
    rows = list(table.values)
    rows[0] = (0.0, 1.0)
    preferred = FrozenSarsaPolicy(replace(table, values=tuple(rows)))
    _, events = play(preferred)
    first = next(event for event in events.events if isinstance(event, RoundCompleted))
    assert first.transition.action == "right"
    assert first.transition.before.state.completed_rounds == StateId(0).index
