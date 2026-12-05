"""Action values for a masked numeric history over a discrete action catalogue."""

from typing import override

import torch
from torch import Tensor, nn

from neural_policy_support.torch.encoders.base import tensor_output
from neural_policy_support.torch.encoders.mlp import NumericMLP
from neural_policy_support.torch.inference import ActionScorer
from neural_policy_support.torch.inputs import Inputs


class DeepQNetwork(ActionScorer):
    def __init__(
        self, numeric_dim: int, encoder: NumericMLP, action_values: nn.Linear
    ) -> None:
        super().__init__()
        self.numeric_dim = numeric_dim
        self.width = action_values.in_features
        self.action_count = action_values.out_features
        self.encoder = encoder
        self.action_values = action_values

    @override
    def action_scores(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> Tensor:
        if mask is None:
            mask = torch.ones_like(numeric[:, :, 0], dtype=torch.bool)
        encoded = self.encoder.forward(numeric, news, mask.bool())
        return tensor_output(self.action_values(encoded))

    @override
    def forward(self, view: Inputs) -> Tensor:
        return self.action_scores(view.numeric, view.news, view.mask)


def build_q_network(
    numeric_dim: int, action_count: int = 3, width: int = 32
) -> DeepQNetwork:
    if min(numeric_dim, width) < 1 or action_count < 2:
        raise ValueError(
            "expected numeric features, a positive hidden width and at least two actions"
        )
    with torch.device("cpu"):
        return DeepQNetwork(
            numeric_dim, NumericMLP(numeric_dim, width), nn.Linear(width, action_count)
        )
