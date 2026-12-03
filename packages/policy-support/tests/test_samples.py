"""Shared player-relative data has an explicit closed outcome vocabulary."""

import pytest

from policy_support.sample import Outcome, RoundSample


@pytest.mark.parametrize(
    "reward,expected", [(2.0, Outcome.WIN), (0.0, Outcome.DRAW), (-2.0, Outcome.LOSS)]
)
def test_outcome_sign(reward: float, expected: Outcome) -> None:
    assert Outcome.from_reward(reward) is expected


def test_joint_sample_preserves_player_order() -> None:
    assert RoundSample("own", "opponent", 1.0, -1.0).joint == ("own", "opponent")
