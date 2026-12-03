"""Fixed-opponent configuration validates the chosen catalogue identity."""

from pydantic import BaseModel, Field

from fixed_policy.policy import FixedPolicy
from game_cli.game import Gesture
from game_engine.domain.choices import ChoiceCatalogue


class FixedOpponentSettings(BaseModel):
    """Always select the configured choice."""

    choice: Gesture = Field(description="The fixed opponent's choice")

    def build(
        self, catalogue: ChoiceCatalogue[Gesture], seed: int | None
    ) -> FixedPolicy[Gesture]:
        return FixedPolicy(self.choice, catalogue)
