"""Explicit frozen Q-learning evaluation, using only framework-free table data."""

from collections.abc import Hashable

from policy_support.tabular.frozen import FrozenTablePolicy


class FrozenQLearningPolicy[ActionT: Hashable](FrozenTablePolicy[ActionT]):
    pass
