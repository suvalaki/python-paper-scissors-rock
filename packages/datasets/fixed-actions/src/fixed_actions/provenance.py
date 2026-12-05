"""Typed fixed generation identity; no artificial RNG or cache state."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import ClassVar, Literal

from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class FixedProvenance[ActionT: Hashable]:
    catalogue: ChoiceCatalogue[ActionT]
    choice: ActionT
    schema: ClassVar[Literal["fixed-actions-v1"]] = "fixed-actions-v1"
