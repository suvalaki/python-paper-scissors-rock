"""Unrepresentable capacities fail before deque construction or policy publication."""

import pytest

from context_matching_policy.builder import ContextMatchingPolicyBuilder
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.memory.limits import MAX_WINDOW, require_window
from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder
from windowed_frequency_policy.builder import WindowedFrequencyPolicyBuilder


def test_capacity_boundary_without_allocating_history() -> None:
    require_window(MAX_WINDOW)
    with pytest.raises(ValueError, match="capacity"):
        require_window(MAX_WINDOW + 1)


def test_all_deque_backed_policies_reject_unrepresentable_capacity() -> None:
    catalogue = ChoiceCatalogue((0, 1))
    for builder in (
        WindowedFrequencyPolicyBuilder[int](MAX_WINDOW + 1),
        RecencyWeightedPolicyBuilder[int](MAX_WINDOW + 1),
        ContextMatchingPolicyBuilder[int](MAX_WINDOW + 1),
    ):
        with pytest.raises(ValueError, match="capacity"):
            builder.build(catalogue)
