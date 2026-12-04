"""Record the seed and runtime boundary for reproducible generation."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import ClassVar, Literal

from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class RandomProvenance[ActionT: Hashable]:
    catalogue: ChoiceCatalogue[ActionT]
    seed: int
    implementation: str
    python_version: str
    schema: ClassVar[Literal["python-random-choice-v1"]] = "python-random-choice-v1"
