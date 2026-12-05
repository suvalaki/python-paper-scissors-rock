"""Fuse trainable interval news embeddings with price observations."""

from typing import override

import torch
from torch import Tensor, nn

from .base import ObservationEncoder, tensor_output
from .fourier import FourierMarketProjection
from .market_attention import MarketAttention


class NewsFusion(ObservationEncoder):
    """Fuse each period's learned mean token embedding before market attention."""

    def __init__(
        self, features: int, vocabulary: int, width: int, calendar_feature: int | None
    ) -> None:
        super().__init__()
        self.project = FourierMarketProjection(features, width, calendar_feature)
        self.embed = nn.Embedding(vocabulary, width, padding_idx=0)
        self.fuse = nn.Linear(2 * width, width)
        self.attention = MarketAttention(width)

    @override
    def forward(self, numeric: Tensor, news: Tensor, mask: Tensor) -> Tensor:
        counts = news.ne(0).sum(-1, keepdim=True).clamp_min(1)
        headlines = self.embed(news).sum(-2) / counts
        periods = self.fuse(torch.cat((self.project(numeric, mask), headlines), dim=-1))
        return tensor_output(self.attention(periods, mask))[:, -1]
