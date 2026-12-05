"""Hierarchical encoding of between-session news."""

from typing import override

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from .base import tensor_output
from .mask import causal_keys
from .rotary import RotaryAttention


class NewsTower(nn.Module):
    """Use separate rotary coordinates for within-period tokens and across-period news."""

    def __init__(self, vocabulary: int, width: int) -> None:
        super().__init__()
        self.embed = nn.Embedding(vocabulary, width, padding_idx=0)
        self.summary = nn.Parameter(torch.zeros(1, 1, width))
        self.words = RotaryAttention(width)
        self.periods = RotaryAttention(width)

    @override
    def forward(self, news: Tensor, mask: Tensor) -> Tensor:
        batch, length, slots = news.shape
        tokens = news.reshape(batch * length, slots)
        valid = tokens.ne(0)
        inputs = torch.cat(
            (self.embed(tokens), self.summary.expand(tokens.size(0), -1, -1)), dim=1
        )
        # The summary is a valid attention key even for a whole period without news.
        allowed = F.pad(valid, (0, 1), value=True)
        positions = (allowed.long().cumsum(dim=-1) - 1).clamp_min(0)
        interval = self.words(inputs, positions, allowed[:, None, None, :])[:, -1]
        interval = interval * valid.any(dim=-1, keepdim=True)
        encoded = interval.reshape(batch, length, -1)
        ordered = torch.arange(length, device=news.device)[None, :]
        past = causal_keys(mask)[:, None]
        return tensor_output(self.periods(encoded, ordered, past))[:, -1]
