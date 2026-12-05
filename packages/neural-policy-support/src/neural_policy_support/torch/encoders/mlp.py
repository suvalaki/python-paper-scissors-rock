"""Summarize the observed price history without attention."""

from typing import override

import torch
from torch import Tensor, nn

from .base import ObservationEncoder, tensor_output


class NumericMLP(ObservationEncoder):
    def __init__(self, features: int, width: int) -> None:
        super().__init__()
        self.project = nn.Sequential(nn.Linear(2 * features, width), nn.Tanh())

    @override
    def forward(self, numeric: Tensor, news: Tensor, mask: Tensor) -> Tensor:
        history = torch.cat(
            (
                numeric[:, -1],
                (numeric * mask.unsqueeze(-1)).sum(1)
                / mask.sum(1, keepdim=True).clamp_min(1),
            ),
            dim=-1,
        )
        return tensor_output(self.project(history))
