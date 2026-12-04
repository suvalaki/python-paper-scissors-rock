"""Limits imposed by the released stock wrapper's int32/float32 conversion."""

from collections.abc import Hashable

import numpy as np

from game_engine.domain.specification import MatrixSpecification
from policy_support.tabular.space import HistorySpace


def validate_stock_space[ActionT: Hashable](
    specification: MatrixSpecification[ActionT], space: HistorySpace
) -> None:
    if space.shape.context_states > 2**31 or space.choice_count > 2**31:
        raise ValueError("stock skrl observation/action IDs must fit signed int32")
    for row in specification.rewards:
        for value in row:
            if abs(value) > float(np.finfo(np.float32).max):
                raise ValueError("matrix rewards exceed the stock float32 range")
            if value != 0 and np.float32(value) == 0:
                raise ValueError("matrix reward underflows the stock float32 range")
