"""Greedy inference over an immutable snapshot of a learned discrete-action policy."""

from abc import ABC, abstractmethod
from copy import deepcopy

import torch
from torch import Tensor, nn


class ActionScorer(nn.Module, ABC):
    @abstractmethod
    def action_scores(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> Tensor:
        """Return one score per legal catalogue action for every batch member."""


class FrozenPolicy:
    """Isolate evaluation parameters and mode from subsequent learner updates."""

    def __init__(self, model: ActionScorer) -> None:
        self._model = deepcopy(model).eval().requires_grad_(False)

    @torch.inference_mode()
    def infer(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> Tensor:
        return self._model.action_scores(numeric, news, mask).argmax(dim=-1)


def freeze_policy(model: ActionScorer) -> FrozenPolicy:
    return FrozenPolicy(model)
