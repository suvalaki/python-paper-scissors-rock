"""Integer spaces with stable identities and bounded NumPy representation."""

import numpy as np
from gymnasium.spaces import Discrete, MultiDiscrete

from policy_support.tabular.space import HistorySpace


def observation_space(space: HistorySpace) -> Discrete[np.int64]:
    if max(space.shape.context_states, space.choice_count) > np.iinfo(np.int64).max:
        raise ValueError("space cardinality exceeds the signed int64 boundary")
    return Discrete(space.shape.context_states)


def public_space(space: HistorySpace) -> MultiDiscrete:
    return MultiDiscrete(np.array([space.shape.context_states] * 2, dtype=np.int64))


def action_index(value: object, count: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError("action must be an integer catalogue index")
    index = int(value)
    if not 0 <= index < count:
        raise ValueError("action index is outside the catalogue")
    return index
