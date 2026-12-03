"""Standalone strategy behavior through its public builder and feedback API."""

from policy_tests.support import CATALOGUE, SPECIFICATION, Harness

from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder


def test_first_completed_opponent_move() -> None:
    game = Harness(RecencyWeightedPolicyBuilder[int]().build(CATALOGUE), SPECIFICATION)
    assert game.choose() == 0
    game.advance(0, 1)
    assert game.choose() == 2
    game.finish()
