"""Human play has a duration and seed, without spectator pacing settings."""

from pydantic import BaseModel, ConfigDict, Field


class PlaySetupValues(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    rounds: int = Field(default=3, ge=1)
    seed: int | None = Field(default=None, ge=0, le=2**63 - 1)
