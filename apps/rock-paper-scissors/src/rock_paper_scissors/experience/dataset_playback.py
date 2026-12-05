"""Resolve match duration when the second seat plays a finite dataset."""

from typing import Self

from pydantic import model_validator

from game_cli.playback.arguments import DatasetPlaybackArguments
from rock_paper_scissors.experience.duration import DurationArguments


class DatasetArguments(DurationArguments, DatasetPlaybackArguments):
    @model_validator(mode="after")
    def require_finite_dataset(self) -> Self:
        if self.dataset is not None and self.forever:
            raise ValueError(
                "dataset playback ends at the last recorded move; remove --forever"
            )
        return self

    @property
    def playback_rounds(self) -> int | None:
        return self.rounds if "rounds" in self.model_fields_set else None
