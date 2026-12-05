"""Only CLI boundary flags are normalized into explicit duration strategies."""

from typing import Self

from pydantic import BaseModel, Field, model_validator
from pydantic_settings import CliImplicitFlag

from game_engine.duration.base import SessionDuration
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit


class DurationArguments(BaseModel):
    rounds: int = Field(
        default=3,
        gt=0,
        description="Positive round limit. Defaults to 3 for policies and all remaining moves for dataset playback.",
    )
    seed: int | None = Field(
        default=None,
        ge=0,
        description="Nonnegative match seed for repeatable random choices. Explicit policy seeds override it.",
    )
    forever: CliImplicitFlag[bool] = Field(
        default=False,
        description="Continue until q, EOF or Ctrl+C instead of a round limit. Cannot be combined with an explicit --rounds.",
    )

    @model_validator(mode="after")
    def exclusive_duration(self) -> Self:
        if self.forever and "rounds" in self.model_fields_set:
            raise ValueError("choose --rounds or --forever, not both")
        return self

    def duration(self) -> SessionDuration:
        return UntilExit() if self.forever else FixedRounds(self.rounds)
