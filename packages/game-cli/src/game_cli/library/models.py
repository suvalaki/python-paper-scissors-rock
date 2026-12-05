"""Immutable library descriptions contain data rather than live policies."""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from pathlib import Path

    from game_cli.library.base import PolicyRecipe
    from game_engine.domain.identities import PlayerId
    from policy_support.tabular.parameters import Algorithm
    from policy_support.tabular.precision import ValuePrecision


@dataclass(frozen=True, slots=True)
class Ready:
    message: str = "Ready"
    status: Literal["ready"] = "ready"


@dataclass(frozen=True, slots=True)
class Unavailable:
    message: str
    status: Literal["unavailable"] = "unavailable"


@dataclass(frozen=True, slots=True)
class Invalid:
    message: str
    status: Literal["invalid"] = "invalid"


type Availability = Ready | Unavailable | Invalid


@dataclass(frozen=True, slots=True)
class ManifestOrigin:
    label: str
    path: Path | None = None


@dataclass(frozen=True, slots=True)
class ConfigurationValue:
    name: str
    value: str


@dataclass(frozen=True, slots=True)
class SavedTableDescription[ActionT: Hashable]:
    actions: tuple[ActionT, ...]
    player: PlayerId
    history: int
    rows: int
    columns: int
    precision: ValuePrecision
    algorithm: Algorithm


@dataclass(frozen=True, slots=True)
class RecipeInspection[ActionT: Hashable]:
    availability: Availability
    positions: tuple[PlayerId, ...]
    artifact: SavedTableDescription[ActionT] | None = None


@dataclass(frozen=True, slots=True)
class LibraryEntry[ActionT: Hashable]:
    id: str
    label: str
    description: str
    origin: ManifestOrigin
    recipe: PolicyRecipe[ActionT]

    @property
    def kind(self) -> str:
        return self.recipe.kind

    @property
    def availability(self) -> Availability:
        return self.recipe.availability()


@dataclass(frozen=True, slots=True)
class PolicyDescription[ActionT: Hashable]:
    id: str
    label: str
    description: str
    kind: str
    origin: ManifestOrigin
    configuration: tuple[ConfigurationValue, ...]
    availability: Availability
    positions: tuple[PlayerId, ...]
    artifact: SavedTableDescription[ActionT] | None = None


@dataclass(frozen=True, slots=True)
class ImportPreview[DefinitionT]:
    target: Path
    entries: tuple[DefinitionT, ...]
    added: tuple[str, ...]
    replaced: tuple[str, ...]
    warnings: tuple[str, ...]
    content: str
    target_digest: str | None
