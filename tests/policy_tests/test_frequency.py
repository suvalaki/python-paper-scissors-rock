"""Empirical beliefs use distributions, evict evidence, and weight by age."""

from cumulative_frequency_policy.builder import CumulativeFrequencyPolicyBuilder
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.specification import MatrixSpecification
from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder
from windowed_frequency_policy.builder import WindowedFrequencyPolicyBuilder

from .support import Harness, harness


def test_cumulative_distribution_and_tie() -> None:
    game = harness(CumulativeFrequencyPolicyBuilder[int]())
    for opponent in (0, 0, 1):
        game.advance(0, opponent)
    # Use all empirical probabilities, rather than countering a modal label.
    assert game.choose() == 1
    for opponent in (1, 2):
        game.advance(0, opponent)
    assert game.choose() == 1
    game.advance(0, 2)
    assert game.choose() == 0


def test_frequency_uses_reward_magnitudes_in_a_noncyclic_game() -> None:
    catalogue = ChoiceCatalogue(("a", "b", "c", "d"))
    specification = MatrixSpecification(
        catalogue,
        (
            (0.0, -2.0, 1.0, 5.0),
            (2.0, 0.0, -1.0, -1.0),
            (-1.0, 1.0, 0.0, 0.0),
            (-5.0, 1.0, 0.0, 0.0),
        ),
    )
    game = Harness(
        CumulativeFrequencyPolicyBuilder[str]().build(catalogue), specification
    )
    for opponent in ("a", "a", "d"):
        game.advance("a", opponent)
    assert game.choose() == "a"  # A rare high reward outweighs the modal response.


def test_window_evicts_old_observations_and_size_one_counters_latest() -> None:
    cumulative = harness(CumulativeFrequencyPolicyBuilder[int]())
    windowed = harness(WindowedFrequencyPolicyBuilder[int](window=2))
    latest = harness(WindowedFrequencyPolicyBuilder[int](window=1))
    for opponent in (0, 0, 0, 1, 1):
        for game in (cumulative, windowed, latest):
            game.advance(0, opponent)
        assert latest.choose() == (opponent + 1) % 3
    assert cumulative.choose() == 1
    assert windowed.choose() == 2


def test_recency_weights_reverse_unweighted_response() -> None:
    plain = harness(WindowedFrequencyPolicyBuilder[int](window=2))
    weighted = harness(RecencyWeightedPolicyBuilder[int](window=2))
    for opponent in (1, 2):
        plain.advance(0, opponent)
        weighted.advance(0, opponent)
    assert plain.choose() == 2
    assert weighted.choose() == 0
    weighted.advance(0, 0)
    weighted.advance(0, 0)
    assert weighted.choose() == 1
