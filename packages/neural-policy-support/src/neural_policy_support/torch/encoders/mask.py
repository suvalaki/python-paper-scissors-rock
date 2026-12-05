"""Compose observation validity with chronological attention."""

import torch
from torch import Tensor


def causal_keys(mask: Tensor) -> Tensor:
    """A padding query may attend to itself, avoiding entirely masked softmax rows."""
    length = mask.size(1)
    past = torch.ones(length, length, dtype=torch.bool, device=mask.device).tril()
    diagonal = torch.eye(length, dtype=torch.bool, device=mask.device)
    return (past & mask[:, None, :]) | diagonal
