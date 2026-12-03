"""Match-level configuration shared by command data and its terminal adapter."""

from pydantic import BaseModel, ConfigDict, Field


class MatchSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rounds: int = Field(default=3, gt=0, description="Number of rounds to play")
    seed: int | None = Field(
        default=None, ge=0, description="Session seed, used as the default policy seed"
    )
