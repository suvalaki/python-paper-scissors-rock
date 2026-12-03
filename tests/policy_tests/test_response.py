"""Exact expected payoffs, tolerance, extreme finite rewards, and stable ties."""

import pytest

from counter_last_policy.builder import CounterLastPolicyBuilder
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.response import best_response

from .support import Harness


def test_expected_response_uses_player_perspective_with_symmetry_tolerance() -> None:
    catalogue = ChoiceCatalogue(("a", "b", "c"))
    specification = MatrixSpecification(
        catalogue,
        ((0.0, -1.0, 0.0), (1.0, 0.0, 2.0), (0.0, -1.9, 0.0)),
        tolerance=0.11,
    )
    # The environment defines SECOND's reward by negating FIRST's table lookup.
    for player in PlayerId:
        for opponent in catalogue.actions:
            game = Harness(
                CounterLastPolicyBuilder[str]().build(catalogue), specification, player
            )
            game.advance("a", opponent)
            column = catalogue.actions.index(opponent)
            payoffs = [
                specification.rewards[row][column]
                if player is PlayerId.FIRST
                else -specification.rewards[column][row]
                for row in range(3)
            ]
            assert game.choose() == catalogue.actions[payoffs.index(max(payoffs))]
    assert best_response(specification, [1, 0, 1], PlayerId.SECOND) == "b"


def test_tolerance_can_change_best_response_between_players() -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue((9, 3, 7)),
        ((0.0, -1.0, -1.01), (1.1, 0.0, 0.0), (1.01, 0.0, 0.0)),
        tolerance=0.11,
    )
    assert best_response(specification, [1, 0, 0], PlayerId.FIRST) == 3
    assert best_response(specification, [1, 0, 0], PlayerId.SECOND) == 7
    assert best_response(specification, [0, 0, 0], PlayerId.FIRST) == 9


def test_extreme_finite_payoffs_and_large_counts_do_not_overflow() -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue((0, 1, 2)),
        ((0.0, -1e308, 1e308), (1e308, 0.0, -1e308), (-1e308, 1e308, 0.0)),
    )
    assert (
        best_response(specification, [10**400, 10**400, 10**400], PlayerId.FIRST) == 0
    )
    assert (
        best_response(specification, [10**400 + 1, 10**400, 10**400], PlayerId.FIRST)
        == 1
    )


def test_invalid_distribution_shape_and_counts_are_rejected() -> None:
    specification = MatrixSpecification(ChoiceCatalogue((0,)), ((0.0,),))
    with pytest.raises(ValueError, match="one weight"):
        best_response(specification, [], PlayerId.FIRST)
    for weight in (-1, True):
        with pytest.raises(ValueError, match="weight"):
            best_response(specification, [weight], PlayerId.FIRST)
