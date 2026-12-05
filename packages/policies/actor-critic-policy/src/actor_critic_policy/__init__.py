"""Actor-critic policy configuration and lazy CPU Torch construction."""

from __future__ import annotations

from typing import TYPE_CHECKING

from neural_policy_support.models import ModelKind as ModelKind

__all__ = ["ModelKind", "build_model", "freeze_policy"]

if TYPE_CHECKING:
    from torch_policy_backend.inference import FrozenPolicy
    from torch_ppo_backend.network import ActorCritic


def build_model(
    kind: ModelKind,
    numeric_dim: int,
    vocab_size: int,
    action_count: int = 3,
    width: int = 32,
    calendar_feature: int | None = None,
) -> ActorCritic:
    from torch_ppo_backend.network import build_model as build

    return build(kind, numeric_dim, vocab_size, action_count, width, calendar_feature)


def freeze_policy(model: ActorCritic) -> FrozenPolicy:
    from torch_policy_backend.inference import freeze_policy as freeze

    return freeze(model)
