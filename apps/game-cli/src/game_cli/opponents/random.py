"""Random-opponent configuration creates its own random stream."""

from random import Random

from pydantic import BaseModel

from game_cli.game import Gesture
from game_engine.domain.choices import ChoiceCatalogue
from random_policy.policy import RandomPolicy


class RandomOpponentSettings(BaseModel):
    """Choose uniformly from the declared actions."""

    def build(
        self, catalogue: ChoiceCatalogue[Gesture], seed: int | None
    ) -> RandomPolicy[Gesture]:
        # Reproducible gameplay requires a deterministic generator.
        return RandomPolicy(Random(seed))  # nosec B311
