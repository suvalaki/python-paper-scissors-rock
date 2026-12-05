"""Optimization settings for clipped discrete-action PPO."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class TrainingConfig:
    episodes: int = 20
    seed: int = 42
    learning_rate: float = 0.001
    update_epochs: int = 3
    minibatch_size: int = 64
    discount: float = 0.0
    clip_ratio: float = 0.2
    entropy_weight: float = 0.01
    value_weight: float = 0.5

    def __post_init__(self) -> None:
        if min(self.episodes, self.update_epochs, self.minibatch_size) < 1:
            raise ValueError("episode, update and minibatch counts must be positive")
        if not 0 <= self.discount <= 1 or not 0 < self.clip_ratio < 1:
            raise ValueError("invalid discount or clipping ratio")
        if not isfinite(self.learning_rate) or self.learning_rate <= 0:
            raise ValueError("learning rate must be finite and positive")
        if not all(
            isfinite(v) and v >= 0 for v in (self.entropy_weight, self.value_weight)
        ):
            raise ValueError("loss weights must be finite and nonnegative")
