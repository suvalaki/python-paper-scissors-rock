"""Longest supported completed context, shorter backoffs, and finite memory."""

from context_matching_policy.builder import ContextMatchingPolicyBuilder
from context_matching_policy.policy import ContextMatchingPolicy
from windowed_frequency_policy.policy import WindowedFrequencyPolicy

from .support import CATALOGUE, SPECIFICATION, Harness, harness


def test_longest_context_support_and_shorter_then_unconditional_backoff() -> None:
    deepest = harness(ContextMatchingPolicyBuilder[int](depth=2, minimum_support=1))
    shorter = harness(ContextMatchingPolicyBuilder[int](depth=2, minimum_support=2))
    fallback = harness(ContextMatchingPolicyBuilder[int](depth=2, minimum_support=3))
    for opponent in (1, 0, 2, 0, 1, 0):
        for game in (deepest, shorter, fallback):
            game.advance(0, opponent)
    # Suffix (paper,rock) previously preceded scissors once.
    assert deepest.choose() == 0
    # Suffix rock preceded paper and scissors: equal weights favour scissors.
    assert shorter.choose() == 2
    # Three observations are needed; no suffix qualifies. All-window counts
    # rock=3,paper=2,scissors=1 favour paper.
    assert fallback.choose() == 1


def test_context_includes_own_actions_and_never_uses_unrevealed_successor() -> None:
    game = harness(ContextMatchingPolicyBuilder[int](depth=1, minimum_support=1))
    for own, opponent in ((0, 1), (0, 2), (1, 1)):
        game.advance(own, opponent)
    # Opponent paper is familiar, but joint (own paper, opponent paper) is new.
    assert game.choose() == 2
    assert game.choose() == 2
    game.advance(0, 0)  # Now the new joint context has an observed successor.
    game.advance(1, 1)
    assert game.choose() == 1


def test_context_window_discards_old_context_and_target_together() -> None:
    game = harness(
        ContextMatchingPolicyBuilder[int](window=3, depth=1, minimum_support=1)
    )
    for opponent in (1, 2, 0, 0, 1):
        game.advance(0, opponent)
    # The original paper -> scissors example has entirely left the window.
    assert game.choose() == 1  # Retained distribution is rock, rock, paper.


def test_bounded_histories_do_not_grow_with_match_length() -> None:
    window = WindowedFrequencyPolicy(CATALOGUE, window=4)
    context = ContextMatchingPolicy(CATALOGUE, window=7, depth=2)
    games = (Harness(window, SPECIFICATION), Harness(context, SPECIFICATION))
    for index in range(100):
        for game in games:
            game.advance(index % 3, (index + 1) % 3)
    assert len(window._moves) == sum(window._counts) == 4
    assert len(context._history) == 7
    for game in games:
        game.finish()
    fresh_window, fresh_context = (
        Harness(window, SPECIFICATION),
        Harness(context, SPECIFICATION),
    )
    assert len(window._moves) == len(context._history) == 0
    assert sum(window._counts) == 0
    assert fresh_window.choose() == fresh_context.choose() == 0
