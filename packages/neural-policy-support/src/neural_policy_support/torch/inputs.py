"""Aligned tensors for a batch of masked temporal observations."""

from dataclasses import dataclass

from torch import Tensor


@dataclass(frozen=True)
class Inputs:
    """Numeric channels, token IDs per interval, and a valid-history mask."""

    numeric: Tensor
    news: Tensor
    mask: Tensor
