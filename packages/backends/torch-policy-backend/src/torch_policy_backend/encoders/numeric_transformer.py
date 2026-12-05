"""Attend over Fourier-encoded market history."""

from typing import override

from torch import Tensor

from .base import ObservationEncoder, tensor_output
from .fourier import FourierMarketProjection
from .market_attention import MarketAttention


class NumericTransformer(ObservationEncoder):
    def __init__(self, features: int, width: int, calendar_feature: int | None) -> None:
        super().__init__()
        self.project = FourierMarketProjection(features, width, calendar_feature)
        self.attention = MarketAttention(width)

    @override
    def forward(self, numeric: Tensor, news: Tensor, mask: Tensor) -> Tensor:
        return tensor_output(self.attention(self.project(numeric, mask), mask))[:, -1]
