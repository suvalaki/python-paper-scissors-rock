"""Policy logits and state values from a configurable observation encoder."""

from typing import override

import torch
from torch import Tensor, nn

from neural_policy_support.torch.encoders.base import ObservationEncoder, tensor_output
from neural_policy_support.torch.factory import ModelKind, build_encoder
from neural_policy_support.torch.inference import ActionScorer


class ActorCritic(ActionScorer):
    def __init__(self, encoder: ObservationEncoder, width: int, actions: int) -> None:
        super().__init__()
        self.encoder = encoder
        if actions < 2:
            raise ValueError("a discrete policy requires at least two actions")
        self.action_count = actions
        self.actor = nn.Linear(width, actions)
        self.critic = nn.Linear(width, 1)

    @override
    def action_scores(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> Tensor:
        return self.forward(numeric, news, mask)[0]

    @override
    def forward(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> tuple[Tensor, Tensor]:
        if mask is None:
            mask = torch.ones_like(numeric[:, :, 0], dtype=torch.bool)
        valid = mask.bool()
        state = self.encoder(numeric * valid.unsqueeze(-1), news, valid)
        return tensor_output(self.actor(state)), tensor_output(
            self.critic(state)
        ).squeeze(-1)


def build_model(
    kind: ModelKind,
    numeric_dim: int,
    vocab_size: int,
    action_count: int = 3,
    width: int = 32,
    calendar_feature: int | None = None,
) -> ActorCritic:
    """Build a model from the serializable parameters stored with its checkpoint."""
    with torch.device("cpu"):
        encoder = build_encoder(kind, numeric_dim, vocab_size, width, calendar_feature)
        return ActorCritic(encoder, width, action_count)
