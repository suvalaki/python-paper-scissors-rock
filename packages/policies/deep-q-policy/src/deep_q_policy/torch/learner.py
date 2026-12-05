"""Off-policy DQN with uniform replay and a periodically synchronized target."""

from copy import deepcopy

import numpy as np
import torch
from torch import Tensor
from torch.nn import functional as F

from deep_q_policy.config import DqnConfig
from deep_q_policy.torch.replay import Replay, ReplayBatch, Transition
from neural_policy_support.torch.inputs import Inputs

from .network import DeepQNetwork


@torch.no_grad()
def bellman_targets(
    batch: ReplayBatch, target: DeepQNetwork, discount: float
) -> Tensor:
    """Time-limit truncations bootstrap from their final observation; terminals stop."""
    future = target.forward(batch.next_views).max(dim=1).values
    return batch.rewards + discount * future * (~batch.terminated)


class Learner:
    def __init__(self, online: DeepQNetwork, config: DqnConfig) -> None:
        self.online = online
        self.config = config
        self.target = deepcopy(online).eval().requires_grad_(False)
        self.rng = np.random.default_rng(config.seed)
        self.memory = Replay(config.capacity)
        self.optimizer = torch.optim.Adam(online.parameters(), lr=config.learning_rate)
        self.steps = 0

    @torch.no_grad()
    def action(self, view: Inputs) -> int:
        if self.rng.random() < self.config.epsilon(self.steps):
            return int(self.rng.integers(self.online.action_count))
        return int(self.online.forward(view).argmax(-1).item())

    def observe(self, step: Transition) -> None:
        self.memory.entries.append(step)
        self.steps += 1
        if (
            self.steps % self.config.update_interval == 0
            and len(self.memory.entries) >= self.config.batch_size
        ):
            self.update()
        if self.steps % self.config.target_interval == 0:
            self.target.load_state_dict(self.online.state_dict())

    def update(self) -> None:
        batch = self.memory.sample(self.rng, self.config.batch_size)
        values = (
            self.online.forward(batch.views)
            .gather(1, batch.actions[:, None])
            .squeeze(1)
        )
        targets = bellman_targets(batch, self.target, self.config.discount)
        loss = F.smooth_l1_loss(values, targets)
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            self.online.parameters(), 1.0, error_if_nonfinite=True
        )
        self.optimizer.step()
