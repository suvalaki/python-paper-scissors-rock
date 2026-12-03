"""Public reset adapter overrides stock's global first-reset seed selection."""

from collections.abc import Hashable
from typing import override

import numpy as np
from pettingzoo.utils.wrappers import BaseParallelWrapper

from game_engine.domain.validation import require_count
from game_pettingzoo.environment import Infos, MatrixParallel
from game_pettingzoo.players import AgentId


class RequestedReset[ActionT: Hashable](
    BaseParallelWrapper[AgentId, np.int64, np.int64]
):
    def __init__(self, target: MatrixParallel[ActionT]) -> None:
        super().__init__(target)
        self._target = target
        self._seed: int | None = None

    def request(self, seed: int | None) -> None:
        if seed is not None:
            require_count(seed, minimum=0, name="seed")
        self._seed = seed

    @override
    def reset(
        self, seed: int | None = None, options: dict[str, object] | None = None
    ) -> tuple[dict[AgentId, np.int64], Infos]:
        return self._target.reset(seed=self._seed, options=options)
