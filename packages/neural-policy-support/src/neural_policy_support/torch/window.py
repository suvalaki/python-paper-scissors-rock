"""Convert an owned domain feature window only when neural inference is selected."""

from typing import override

import torch

from neural_policy_support.base import Inference
from neural_policy_support.observations import FeatureWindow
from neural_policy_support.torch.inference import ActionScorer, freeze_policy


class WindowPolicy(Inference[FeatureWindow, int]):
    def __init__(self, model: ActionScorer) -> None:
        self._policy = freeze_policy(model)

    @override
    def infer(self, observation: FeatureWindow, /) -> int:
        result = self._policy.infer(
            torch.tensor((observation.numeric,), dtype=torch.float32, device="cpu"),
            torch.tensor((observation.news,), dtype=torch.long, device="cpu"),
            torch.tensor((observation.mask,), dtype=torch.bool, device="cpu"),
        )
        return int(result.item())
