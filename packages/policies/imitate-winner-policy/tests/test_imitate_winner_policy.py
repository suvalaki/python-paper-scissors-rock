"""Standalone strategy behavior through its public builder and feedback API."""

from policy_tests.support import CATALOGUE, SPECIFICATION, Harness

from imitate_winner_policy.builder import ImitateWinnerPolicyBuilder


def test_first_completed_opponent_move() -> None:
    game = Harness(ImitateWinnerPolicyBuilder[int]().build(CATALOGUE), SPECIFICATION)
    assert game.choose() == 0
    game.advance(0, 1)
    assert game.choose() == 1
    game.finish()
