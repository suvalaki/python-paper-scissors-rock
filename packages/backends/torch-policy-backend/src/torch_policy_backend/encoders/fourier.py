"""Fourier coordinates of numeric history and elapsed time."""

from typing import override

import torch
from torch import Tensor, nn

from .base import tensor_output


class FourierMarketProjection(nn.Module):
    """Retain raw features plus Fourier coordinates of their values and session lags."""

    value_frequencies: Tensor
    time_frequencies: Tensor

    def __init__(self, features: int, width: int, calendar_feature: int | None) -> None:
        super().__init__()
        self.calendar_feature = calendar_feature
        self.register_buffer("value_frequencies", torch.pi * 2 ** torch.arange(4.0))
        self.register_buffer(
            "time_frequencies", 2 * torch.pi / 4 ** torch.arange(1.0, 5.0)
        )
        self.project = nn.Linear(features * 9 + 8, width)

    @override
    def forward(self, numeric: Tensor, mask: Tensor) -> Tensor:
        phases = numeric.unsqueeze(-1) * self.value_frequencies
        # The decision session has lag zero, independent of window length.
        gaps = mask.to(numeric.dtype)
        if self.calendar_feature is not None:
            gaps = gaps * numeric[:, :, self.calendar_feature]
        elapsed = gaps.cumsum(dim=1)
        time = (elapsed - elapsed[:, -1:]).unsqueeze(-1) * self.time_frequencies
        clock = torch.cat((time.sin(), time.cos()), dim=-1)
        return tensor_output(
            self.project(
                torch.cat(
                    (
                        numeric,
                        phases.sin().flatten(-2),
                        phases.cos().flatten(-2),
                        clock,
                    ),
                    dim=-1,
                )
            )
        )
