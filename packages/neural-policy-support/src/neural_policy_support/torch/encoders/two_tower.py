"""Independent news and numeric towers with multiplicative fusion."""

from typing import override

import torch
from torch import Tensor, nn

from .base import ObservationEncoder, tensor_output
from .news import NewsTower
from .numeric_transformer import NumericTransformer


class TwoTower(ObservationEncoder):
    def __init__(
        self, features: int, vocabulary: int, width: int, calendar_feature: int | None
    ) -> None:
        super().__init__()
        self.market = NumericTransformer(features, width, calendar_feature)
        self.news = NewsTower(vocabulary, width)
        self.merge = nn.Sequential(nn.Linear(width * 3, width), nn.Tanh())

    @override
    def forward(self, numeric: Tensor, news: Tensor, mask: Tensor) -> Tensor:
        market = self.market(numeric, news, mask)
        text = self.news(news, mask)
        return tensor_output(
            self.merge(torch.cat((market, text, market * text), dim=-1))
        )
