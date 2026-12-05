"""Actor-critic policy configuration and lazy CPU Torch construction."""

from __future__ import annotations

from typing import TYPE_CHECKING

from neural_policy_support.models import ModelKind as ModelKind

__all__ = ["ModelKind", "build_model", "freeze_policy"]

if TYPE_CHECKING:
    from actor_critic_policy.torch.network import ActorCritic
    from neural_policy_support.torch.inference import FrozenPolicy


def build_model(
    kind: ModelKind,
    numeric_dim: int,
    vocab_size: int,
    action_count: int = 3,
    width: int = 32,
    calendar_feature: int | None = None,
) -> ActorCritic:
    from actor_critic_policy.torch.network import build_model as build

    return build(kind, numeric_dim, vocab_size, action_count, width, calendar_feature)


def freeze_policy(model: ActorCritic) -> FrozenPolicy:
    from neural_policy_support.torch.inference import freeze_policy as freeze

    return freeze(model)
