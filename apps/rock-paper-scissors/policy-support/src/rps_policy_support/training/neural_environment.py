"""Numeric views of matrix-engine RPS against a cycling opponent."""

from __future__ import annotations

from typing import override

import numpy as np

from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.environment import MatrixParallel
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.space import HistorySpace
from policy_training.neural.environments.base import (
    ChoiceEnv,
    Observation,
    Step,
    empty_window,
)
from rps_game_definition.game import STANDARD_GAME


class RpsEnv(ChoiceEnv):
    """Real matrix-engine game against rock→paper→scissors with a seeded initial phase."""

    def __init__(self, horizon: int = 64, window: int = 8) -> None:
        super().__init__(window, "cycling_rps_v0")
        self._core = MatrixParallel(
            MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME)),
            STANDARD_GAME,
            HistorySpace(3, 0, TableLimits(1, 3, 12)),
            horizon,
        )
        self._history = empty_window(window)
        self._opponent = self._round = 0

    def _view(self) -> Observation:
        return {
            "numeric": self._history["numeric"].copy(),
            "mask": self._history["mask"].copy(),
            "news": self._history["news"].copy(),
        }

    @override
    def _start(self, seed: int | None) -> Observation:
        self._core.reset(seed=seed)
        self._history = empty_window(self.window)
        self._opponent = int(np.random.default_rng(seed).integers(3))
        self._round = 0
        return self._view()

    @override
    def _advance(self, action: int) -> Step:
        opponent = self._opponent
        _, rewards, terminal, cutoff, _ = self._core.step(
            {"first": np.int64(action), "second": np.int64(opponent)}
        )
        numeric, mask = self._history["numeric"], self._history["mask"]
        numeric[:-1], mask[:-1] = numeric[1:], mask[1:]
        numeric[-1] = 0
        numeric[-1, action] = numeric[-1, 3 + opponent] = 1
        mask[-1] = 1
        self._opponent = (opponent + 1) % 3
        self._round += 1
        return self._result(
            self._view(),
            rewards["first"],
            self._opponent,
            str(self._round),
            terminated=terminal["first"],
            truncated=cutoff["first"],
        )

    @override
    def close(self) -> None:
        self._core.close()
        self.agents = []
