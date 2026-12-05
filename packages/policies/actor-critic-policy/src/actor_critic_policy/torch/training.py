"""CPU PPO sampler and optimizer independent of environment and evaluation."""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import Tensor

from actor_critic_policy.torch.rollouts import Batch

if TYPE_CHECKING:
    from actor_critic_policy.config import TrainingConfig
    from actor_critic_policy.torch.network import ActorCritic
    from actor_critic_policy.torch.rollouts import RewardTrajectory
    from neural_policy_support.torch.inputs import Inputs


class PPOLearner:
    def __init__(self, model: ActorCritic, config: TrainingConfig) -> None:
        self.model = model
        self.config = config
        self.optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)
        self.generator = torch.Generator().manual_seed(config.seed)

    @torch.no_grad()
    def sample(self, view: Inputs) -> tuple[int, Tensor, Tensor]:
        logits, values = self.model.forward(view.numeric, view.news, view.mask)
        log_probs = logits.log_softmax(dim=-1)
        action = int(
            torch.multinomial(log_probs.exp(), 1, generator=self.generator).item()
        )
        return action, log_probs[0, action], values[0]

    def update(self, episode: RewardTrajectory) -> None:
        batch = Batch.from_episode(episode, self.config.discount)
        for _ in range(self.config.update_epochs):
            order = torch.randperm(len(episode.actions), generator=self.generator)
            for indices in order.split(self.config.minibatch_size):
                self.optimizer.zero_grad(set_to_none=True)
                loss = batch.loss(self.model, indices, self.config)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(), 0.5, error_if_nonfinite=True
                )
                self.optimizer.step()
