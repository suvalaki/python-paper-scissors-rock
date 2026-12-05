"""Deep-Q policy configuration and lazy CPU Torch construction."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deep_q_policy.torch.network import DeepQNetwork
    from neural_policy_support.torch.inference import FrozenPolicy


def build_q_network(
    numeric_dim: int, action_count: int = 3, width: int = 32
) -> DeepQNetwork:
    from deep_q_policy.torch.network import build_q_network as build

    return build(numeric_dim, action_count, width)


def freeze_policy(model: DeepQNetwork) -> FrozenPolicy:
    from neural_policy_support.torch.inference import freeze_policy as freeze

    return freeze(model)
