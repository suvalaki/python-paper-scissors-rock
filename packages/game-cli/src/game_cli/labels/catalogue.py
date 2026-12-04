"""Validate a complete, unambiguous set of names for a finite catalogue."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.labels.base import ActionLabels
from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class CatalogueLabels[ActionT: Hashable](ActionLabels[ActionT]):
    catalogue: ChoiceCatalogue[ActionT]
    names: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.names, tuple) or len(self.names) != len(
            self.catalogue.actions
        ):
            raise ValueError("supply one immutable label per catalogue action")
        normalized = tuple(name.strip().casefold() for name in self.names)
        if any(not name for name in normalized) or len(set(normalized)) != len(
            normalized
        ):
            raise ValueError("action labels must be nonempty and unique ignoring case")
        reserved = {"q", "quit", "exit"}
        if any(name in reserved or name.isdecimal() for name in normalized):
            raise ValueError(
                "action labels cannot use quit commands or numbered choices"
            )

    @override
    def label(self, action: ActionT, /) -> str:
        return self.names[self.catalogue.actions.index(action)]
