"""Framework-independent DQN configuration."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class DqnConfig:
    episodes: int = 20
    seed: int = 42
    learning_rate: float = 0.001
    discount: float = 0.9
    capacity: int = 2048
    batch_size: int = 32
    update_interval: int = 4
    target_interval: int = 96
    epsilon_end: float = 0.1
    epsilon_decay_steps: int = 800

    def __post_init__(self) -> None:
        if (
            min(
                self.episodes,
                self.batch_size,
                self.update_interval,
                self.target_interval,
                self.epsilon_decay_steps,
            )
            < 1
        ):
            raise ValueError("DQN step and batch counts must be positive")
        if self.batch_size > self.capacity:
            raise ValueError("replay capacity must hold one batch")
        if not 0 <= self.discount <= 1 or not 0 <= self.epsilon_end <= 1:
            raise ValueError("discount and exploration must lie in [0,1]")
        if self.learning_rate <= 0 or not isfinite(self.learning_rate):
            raise ValueError("learning rate must be positive and finite")

    def epsilon(self, step: int) -> float:
        share = min(step / self.epsilon_decay_steps, 1.0)
        return (1 - share) + share * self.epsilon_end
