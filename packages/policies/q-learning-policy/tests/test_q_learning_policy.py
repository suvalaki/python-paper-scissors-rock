"""Q-learning policy retention, frozen evaluation and recovery through real games."""

from dataclasses import replace
from typing import assert_type

import pytest
from tabular_policy_tests.generic_game import play_spec
from tabular_policy_tests.support import SPEC, BrokenHistory, play

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import CompletedSession, FailedSession
from game_engine.domain.specification import MatrixSpecification
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import Algorithm, LearningParameters
from q_learning_policy.builder import QLearningPolicyBuilder
from skrl_policy_support.snapshots import BackendSnapshot


@pytest.mark.parametrize("player", list(PlayerId))
@pytest.mark.parametrize("history", [0, 1, 2])
def test_persistent_values_fresh_context_and_immutable_frozen_component(
    player: PlayerId, history: int
) -> None:
    policy = QLearningPolicyBuilder[str](
        TablePolicyOptions(history=history), seed=17
    ).build(SPEC.catalogue)
    report, _ = play(policy, player)
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    initial = policy.snapshot()
    assert_type(initial, BackendSnapshot[str])
    assert initial.algorithm is Algorithm.Q_LEARNING and initial.updates == 4
    report, _ = play(policy, player, rounds=3)
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    assert policy.snapshot().updates == 7
    frozen = policy.frozen()
    table = frozen.table
    result, _ = play(frozen, player)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert frozen.table is table and frozen.table == policy.snapshot().table
    with pytest.raises(AttributeError):
        object.__setattr__(frozen, "table", table)
    restored = QLearningPolicyBuilder[str](
        TablePolicyOptions(history=history), seed=99
    ).build(SPEC.catalogue)
    restored.restore(policy.snapshot())
    play(policy, player)
    play(restored, player)
    assert policy.snapshot() == restored.snapshot()


@pytest.mark.parametrize("count", [1, 3, 9])
def test_arbitrary_indexed_catalogues(count: int) -> None:
    choices = ChoiceCatalogue(tuple(ChoiceId(90 - i * 3) for i in range(count)))
    spec = MatrixSpecification(
        choices, tuple(tuple(float(j - i) for j in range(count)) for i in range(count))
    )
    policy = QLearningPolicyBuilder[ChoiceId](seed=17).build(choices)
    result = play_spec(policy, spec, PlayerId.FIRST)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert policy.snapshot().table.metadata.specification == spec


def test_gamma_zero_is_the_immediate_reward_value_baseline() -> None:
    from policy_support.tabular.objective import ContinuingDiscountedReward

    policy = QLearningPolicyBuilder[str](
        TablePolicyOptions(history=0, objective=ContinuingDiscountedReward(0)),
        LearningParameters(0.25, 0),
        17,
    ).build(SPEC.catalogue)
    result, _ = play(policy, PlayerId.FIRST, rounds=6)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert policy.snapshot().table.values[0][0] == pytest.approx(2 * (1 - 0.75**6))


def test_lost_feedback_and_rejected_foreign_algorithm_do_not_silently_reuse_state() -> (
    None
):
    builder = QLearningPolicyBuilder[str](seed=17)
    policy = builder.build(SPEC.catalogue)
    play(policy, PlayerId.FIRST)
    saved = policy.snapshot()
    target = builder.build(SPEC.catalogue)
    with pytest.raises(ValueError):
        target.restore(replace(saved, algorithm=Algorithm.SARSA))
    with pytest.raises(RuntimeError):
        target.snapshot()
    result, _ = play(target, PlayerId.SECOND)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    failed, _ = play(target, history_type=BrokenHistory)
    assert (
        isinstance(failed.outcome, FailedSession)
        and failed.outcome.progress.completed_rounds == 1
    )
    with pytest.raises(RuntimeError):
        target.snapshot()
    target.reset_learned()
    assert target.snapshot().updates == 0
