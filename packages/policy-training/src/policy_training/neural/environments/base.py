"""Shared PettingZoo observation and lifecycle for one externally controlled policy."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, TypedDict, cast, override

import numpy as np
from gymnasium import spaces
from pettingzoo import ParallelEnv

if TYPE_CHECKING:
    from numpy.typing import NDArray


AGENT = "policy"
FEATURES = 6
NEWS_TOKENS = 24
VOCAB_SIZE = 4096


class Observation(TypedDict):
    numeric: NDArray[np.float32]
    mask: NDArray[np.int8]
    news: NDArray[np.int64]


type Infos = dict[str, dict[str, object]]
type Step = tuple[
    dict[str, Observation], dict[str, float], dict[str, bool], dict[str, bool], Infos
]


def empty_window(
    window: int, numeric_dim: int = FEATURES, token_count: int = NEWS_TOKENS
) -> Observation:
    return {
        "numeric": np.zeros((window, numeric_dim), dtype=np.float32),
        "mask": np.zeros(window, dtype=np.int8),
        "news": np.zeros((window, token_count), dtype=np.int64),
    }


class ChoiceEnv(ParallelEnv[str, Observation, int], ABC):
    """One learner acts at each decision; outcomes become visible after the step."""

    def __init__(
        self,
        window: int,
        name: str,
        *,
        action_count: int = 3,
        numeric_dim: int = FEATURES,
        token_count: int = NEWS_TOKENS,
        vocab_size: int = VOCAB_SIZE,
    ) -> None:
        if min(window, numeric_dim, token_count, vocab_size) < 1 or action_count < 2:
            raise ValueError("invalid history or action dimensions")
        self.metadata = {"name": name, "render_modes": []}
        self.action_count = action_count
        self.window = window
        self.possible_agents = [AGENT]
        self.agents: list[str] = []
        self.observation_spaces = {
            AGENT: cast(
                "spaces.Space[Observation]",
                spaces.Dict(
                    {
                        "numeric": spaces.Box(
                            -np.inf, np.inf, (window, numeric_dim), dtype=np.float32
                        ),
                        "mask": spaces.MultiBinary(window),
                        "news": spaces.Box(
                            0, vocab_size - 1, (window, token_count), dtype=np.int64
                        ),
                    }
                ),
            )
        }
        self.action_spaces = {
            AGENT: cast("spaces.Space[int]", spaces.Discrete(action_count))
        }

    @override
    def action_space(self, agent: str) -> spaces.Space[int]:
        return self.action_spaces[agent]

    @override
    def observation_space(self, agent: str) -> spaces.Space[Observation]:
        return self.observation_spaces[agent]

    @override
    def reset(
        self, seed: int | None = None, options: dict[str, object] | None = None
    ) -> tuple[dict[str, Observation], Infos]:
        self.action_spaces[AGENT].seed(seed)
        self.observation_spaces[AGENT].seed(seed)
        observation = self._start(seed)
        self.agents = [AGENT]
        return {AGENT: observation}, {AGENT: {}}

    @abstractmethod
    def _start(self, seed: int | None) -> Observation: ...

    @abstractmethod
    def _advance(self, action: int) -> Step: ...

    @override
    def step(self, actions: dict[str, int]) -> Step:
        if not self.agents:
            if not actions:
                return {}, {}, {}, {}, {}
            raise RuntimeError("reset before stepping")
        if set(actions) != {AGENT}:
            raise ValueError("provide exactly the learner action")
        action = actions[AGENT]
        if (
            isinstance(action, (bool, np.bool_))
            or not isinstance(action, (int, np.integer))
            or not 0 <= action < self.action_count
        ):
            raise ValueError("action outside the declared catalogue")
        return self._advance(int(action))

    def _result(
        self,
        obs: Observation,
        reward: float,
        target: int,
        sample_id: str,
        *,
        terminated: bool,
        truncated: bool,
    ) -> Step:
        if terminated or truncated:
            self.agents = []
        return (
            {AGENT: obs},
            {AGENT: reward},
            {AGENT: terminated},
            {AGENT: truncated},
            {AGENT: {"target": target, "sample_id": sample_id}},
        )
