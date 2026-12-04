"""Rejected first restores cannot bind a policy to foreign player metadata."""

from dataclasses import replace
from typing import Literal

import pytest
from tabular_policy_tests.support import SPEC, play

from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import CompletedSession
from policy_support.tabular.parameters import Algorithm, LearningParameters
from sarsa_policy.builder import SarsaPolicyBuilder


@pytest.mark.parametrize("damage", ["algorithm", "parameters", "random-state"])
def test_rejected_first_restore_leaves_policy_unbound_and_usable(
    damage: Literal["algorithm", "parameters", "random-state"],
) -> None:
    builder = SarsaPolicyBuilder[str](seed=17)
    original = builder.build(SPEC.catalogue)
    play(original, PlayerId.FIRST)
    saved = original.snapshot()
    if damage == "algorithm":
        rejected = replace(saved, algorithm=Algorithm.Q_LEARNING)
    elif damage == "parameters":
        rejected = replace(saved, parameters=LearningParameters(0.2, 0.1))
    else:
        rejected = replace(saved, random_state=b"invalid")
    target = builder.build(SPEC.catalogue)
    with pytest.raises((ValueError, RuntimeError)):
        target.restore(rejected)
    with pytest.raises(RuntimeError, match="start a session"):
        target.snapshot()
    result, _ = play(target, PlayerId.SECOND)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert target.snapshot().table.metadata.player is PlayerId.SECOND
