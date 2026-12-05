"""Replay memory holds the observed reward and terminal state for each action."""

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import torch
from torch import Tensor

from neural_policy_support.torch.inputs import Inputs


@dataclass(frozen=True)
class Transition:
    view: Inputs
    action: int
    reward: float
    next_view: Inputs
    terminated: bool


def stack(views: Sequence[Inputs]) -> Inputs:
    return Inputs(
        torch.cat([view.numeric for view in views]),
        torch.cat([view.news for view in views]),
        torch.cat([view.mask for view in views]),
    )


@dataclass(frozen=True)
class ReplayBatch:
    views: Inputs
    actions: Tensor
    rewards: Tensor
    next_views: Inputs
    terminated: Tensor


class Replay:
    def __init__(self, capacity: int) -> None:
        self.entries: deque[Transition] = deque(maxlen=capacity)

    def sample(self, rng: np.random.Generator, size: int) -> ReplayBatch:
        indices = rng.choice(len(self.entries), size=size, replace=False)
        batch = [self.entries[int(i)] for i in indices]
        return ReplayBatch(
            stack([t.view for t in batch]),
            torch.tensor([t.action for t in batch]),
            torch.tensor([t.reward for t in batch], dtype=torch.float32),
            stack([t.next_view for t in batch]),
            torch.tensor([t.terminated for t in batch]),
        )
