"""Contracts and output checks for PyTorch observation encoders."""

from abc import ABC, abstractmethod
from typing import override

from torch import Tensor, nn


class ObservationEncoder(nn.Module, ABC):
    """Encode one causal window per batch member into one decision vector."""

    @abstractmethod
    @override
    def forward(self, numeric: Tensor, news: Tensor, mask: Tensor) -> Tensor:
        """Read [batch, periods, features] and [batch, periods, token slots]."""


def tensor_output(value: object) -> Tensor:
    """Check the result of a dynamically typed PyTorch module call."""
    if isinstance(value, Tensor):
        return value
    raise TypeError("expected the neural layer to return a Tensor")
