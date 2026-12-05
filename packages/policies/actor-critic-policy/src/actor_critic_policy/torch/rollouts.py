"""Clipped surrogate loss on a complete on-policy trajectory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

import torch
from torch import Tensor

if TYPE_CHECKING:
    from collections.abc import Sequence

    from actor_critic_policy.config import TrainingConfig
    from actor_critic_policy.torch.network import ActorCritic
    from neural_policy_support.torch.inputs import Inputs


class RewardTrajectory(Protocol):
    """Only sampled decisions and realized rewards enter the policy update."""

    @property
    def views(self) -> Sequence[Inputs]: ...

    @property
    def actions(self) -> Sequence[int]: ...

    @property
    def log_probs(self) -> Sequence[Tensor]: ...

    @property
    def values(self) -> Sequence[Tensor]: ...

    @property
    def rewards(self) -> Sequence[float]: ...

    @property
    def bootstrap(self) -> float: ...


@dataclass(frozen=True)
class Batch:
    numeric: Tensor
    news: Tensor
    mask: Tensor
    actions: Tensor
    old_log_probs: Tensor
    returns: Tensor
    advantages: Tensor

    @classmethod
    def from_episode(cls, episode: RewardTrajectory, discount: float) -> Batch:
        discounted = list(episode.rewards)
        running = episode.bootstrap
        for i in reversed(range(len(discounted))):
            running = discounted[i] + discount * running
            discounted[i] = running
        returns = torch.tensor(discounted, dtype=torch.float32)
        advantages = returns - torch.stack(tuple(episode.values))
        if advantages.numel() > 1 and advantages.std(unbiased=False).item() > 1e-8:
            advantages = (advantages - advantages.mean()) / advantages.std(
                unbiased=False
            )
        return cls(
            torch.cat([x.numeric for x in episode.views]),
            torch.cat([x.news for x in episode.views]),
            torch.cat([x.mask for x in episode.views]),
            torch.tensor(episode.actions),
            torch.stack(tuple(episode.log_probs)),
            returns,
            advantages,
        )

    def loss(
        self, model: ActorCritic, indices: Tensor, config: TrainingConfig
    ) -> Tensor:
        logits, values = model.forward(
            self.numeric[indices], self.news[indices], self.mask[indices]
        )
        log_probs = logits.log_softmax(dim=-1)
        log_selected = log_probs.gather(1, self.actions[indices, None]).squeeze(1)
        entropy = -(log_probs.exp() * log_probs).sum(-1)
        ratio = (log_selected - self.old_log_probs[indices]).exp()
        clipped = ratio.clamp(1 - config.clip_ratio, 1 + config.clip_ratio)
        advantage = self.advantages[indices]
        actor_loss = -torch.minimum(ratio * advantage, clipped * advantage).mean()
        value_loss = (values - self.returns[indices]).square().mean()
        return (
            actor_loss
            + config.value_weight * value_loss
            - config.entropy_weight * entropy.mean()
        )
