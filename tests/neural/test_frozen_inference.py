"""Frozen inference preserves the evaluation snapshot when training continues."""

from typing import override

import torch
from torch import Tensor, nn

from neural_policy_support.torch.inference import ActionScorer, freeze_policy


class CatalogueScores(ActionScorer):
    def __init__(self) -> None:
        super().__init__()
        self.scores = nn.Parameter(torch.tensor([0.2, 0.4, -0.1, 0.8]))

    @override
    def action_scores(
        self, numeric: Tensor, news: Tensor, mask: Tensor | None = None
    ) -> Tensor:
        return self.scores.expand(numeric.size(0), -1)


def test_training_updates_do_not_change_frozen_actions() -> None:
    online = CatalogueScores()
    frozen = freeze_policy(online)
    with torch.no_grad():
        online.scores[0] = 1.0
    numeric = torch.zeros(2, 1, 1)
    news = torch.zeros(2, 1, 1, dtype=torch.long)
    result = frozen.infer(numeric, news)
    assert online.training and online.scores.requires_grad
    assert online.action_scores(numeric, news).argmax(-1).tolist() == [0, 0]
    assert result.tolist() == [3, 3]
    assert not result.requires_grad
