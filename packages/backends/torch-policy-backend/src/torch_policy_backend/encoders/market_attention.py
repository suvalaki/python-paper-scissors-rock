"""Causal market attention with left-padded windows."""

from typing import override

from torch import Tensor, nn

from .base import tensor_output
from .mask import causal_keys


class MarketAttention(nn.Module):
    def __init__(self, width: int) -> None:
        super().__init__()
        self.layer = nn.TransformerEncoderLayer(
            width, 2, width * 2, dropout=0.0, batch_first=True, activation="gelu"
        )

    @override
    def forward(self, sequence: Tensor, mask: Tensor) -> Tensor:
        disallowed = ~causal_keys(mask).repeat_interleave(2, dim=0)
        return tensor_output(self.layer(sequence, src_mask=disallowed))
