"""Validated static learning parameters; behavior selection uses named adapters."""

from dataclasses import dataclass
from enum import Enum

from game_engine.domain.validation import require_finite


class Algorithm(Enum):
    SARSA = "sarsa"
    Q_LEARNING = "q-learning"


@dataclass(frozen=True, slots=True)
class LearningParameters:
    learning_rate: float = 0.1
    epsilon: float = 0.1

    def __post_init__(self) -> None:
        require_finite(self.learning_rate, name="learning rate")
        require_finite(self.epsilon, name="epsilon")
        if not 0 < self.learning_rate <= 1 or not 0 <= self.epsilon <= 1:
            raise ValueError("learning rate must be in (0,1] and epsilon in [0,1]")


DEFAULT_PARAMETERS = LearningParameters()
