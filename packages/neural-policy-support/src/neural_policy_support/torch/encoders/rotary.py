"""Rotary attention for news tokens and period embeddings."""

from typing import override

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from .base import tensor_output


class RotaryAttention(nn.Module):
    """Rotate query/key channel pairs by token position before masked attention."""

    inverse_frequencies: Tensor

    def __init__(self, width: int) -> None:
        super().__init__()
        self.heads = 2
        dimension = width // self.heads
        inverse = 10000 ** (-torch.arange(0, dimension, 2) / dimension)
        self.register_buffer("inverse_frequencies", inverse)
        self.qkv = nn.Linear(width, 3 * width)
        self.mix = nn.Linear(width, width)
        self.norm = nn.LayerNorm(width)
        self.mlp = nn.Sequential(
            nn.Linear(width, width * 2), nn.GELU(), nn.Linear(width * 2, width)
        )
        self.output_norm = nn.LayerNorm(width)

    def rotate(self, x: Tensor, angle: Tensor) -> Tensor:
        even, odd = x[..., ::2], x[..., 1::2]
        return torch.stack(
            (
                even * angle.cos() - odd * angle.sin(),
                even * angle.sin() + odd * angle.cos(),
            ),
            dim=-1,
        ).flatten(-2)

    @override
    def forward(self, sequence: Tensor, positions: Tensor, allowed: Tensor) -> Tensor:
        batch, length, width = sequence.shape
        qkv = self.qkv(sequence).reshape(
            batch, length, 3, self.heads, width // self.heads
        )
        query, key, value = qkv.permute(2, 0, 3, 1, 4).unbind(0)
        angle = positions[:, None, :, None] * self.inverse_frequencies
        mixed = F.scaled_dot_product_attention(
            self.rotate(query, angle), self.rotate(key, angle), value, attn_mask=allowed
        )
        hidden = self.norm(
            sequence + self.mix(mixed.transpose(1, 2).reshape_as(sequence))
        )
        return tensor_output(self.output_norm(hidden + self.mlp(hidden)))
