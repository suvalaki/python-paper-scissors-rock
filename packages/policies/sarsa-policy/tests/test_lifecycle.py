"""Chosen-decision lifecycle checks and incomplete-delivery fault boundaries."""

from typing import override
from uuid import uuid4

import pytest
from tabular_policy_tests.support import SPEC, CancelParticipant, play

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import (
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.outcomes import FailedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Continuing
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.options import TablePolicyOptions
from sarsa_policy.builder import SarsaPolicyBuilder
from sarsa_policy.policy import SarsaPolicy


def test_repeated_choices_and_active_session_guards_do_not_repeat_draws() -> None:
    outcomes = []
    for repetitions in (1, 4):
        policy = SarsaPolicyBuilder[str](seed=17).build(SPEC.catalogue)
        env = MatrixEnvironment(ZeroSumMatrixRules(SPEC))
        identity = SessionId(uuid4())
        views = env.reset(SessionContext(identity))
        with pytest.raises(ValueError):
            policy.choose(views.first)
        policy.receive(SessionStarted(identity, PlayerId.FIRST, views.first))
        with pytest.raises(RuntimeError):
            policy.reset_learned()
        for turn in range(1, 4):
            observation = env.observe(PlayerId.FIRST)
            choices = [policy.choose(observation) for _ in range(repetitions)]
            assert len(set(choices)) == 1
            record = env.step(
                JointAction(DecisionId(identity, turn), PlayerPair(choices[0], "right"))
            )
            event = RoundCompleted(
                record.decision,
                PlayerId.FIRST,
                record.players.first,
                RoundLimitReached() if turn == 3 else Continuing(),
            )
            policy.receive(event)
            with pytest.raises(ValueError):
                policy.receive(event)
            with pytest.raises(ValueError):
                policy.choose(observation)
        with pytest.raises(ValueError):
            policy.choose(env.observe(PlayerId.FIRST))
        policy.receive(
            SessionFinished(
                identity, PlayerId.FIRST, 3, SessionEndReason.ROUND_BUDGET_REACHED
            )
        )
        outcomes.append(policy.snapshot())
    assert outcomes[0] == outcomes[1]


class FailedUpdatePolicy(SarsaPolicy[str]):
    @override
    def _learn(self, sample: LearningSample[StateId, str]) -> None:
        super()._learn(sample)
        raise RuntimeError("failure after confirmed backend call")


def test_failed_policy_update_and_cancelled_pending_choice_are_distinct() -> None:
    original = SarsaPolicyBuilder[str](seed=17).build(SPEC.catalogue)
    play(original)
    snapshot = original.snapshot()
    options = TablePolicyOptions()
    failed = FailedUpdatePolicy(
        SPEC.catalogue,
        options.space(SPEC.catalogue),
        options.objective,
        snapshot.parameters,
        17,
    )
    report, _ = play(failed)
    assert (
        isinstance(report.outcome, FailedSession)
        and report.outcome.progress.completed_rounds == 1
    )
    with pytest.raises(RuntimeError):
        failed.snapshot()
    failed.reset_learned()
    assert failed.snapshot().updates == 0
    original.reset_learned()
    play(original, PlayerId.FIRST, opponent=CancelParticipant())
    assert original.snapshot().updates == 0
