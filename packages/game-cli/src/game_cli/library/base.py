"""Recipes retain the action relationship through inspection and construction."""

from abc import abstractmethod
from collections.abc import Hashable
from pathlib import Path
from typing import Protocol

from game_cli.library.models import (
    Availability,
    ConfigurationValue,
    ImportPreview,
    RecipeInspection,
)
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification


class PolicyRecipe[ActionT: Hashable](Protocol):
    @property
    @abstractmethod
    def kind(self) -> str: ...

    @abstractmethod
    def availability(self) -> Availability: ...

    @abstractmethod
    def configuration_values(self) -> tuple[ConfigurationValue, ...]: ...

    @abstractmethod
    def inspect(
        self, specification: MatrixSpecification[ActionT]
    ) -> RecipeInspection[ActionT]: ...

    @abstractmethod
    def prepare(
        self,
        specification: MatrixSpecification[ActionT],
        player: PlayerId,
        seed: int | None,
    ) -> ConfiguredOpponent[ActionT]: ...


class PolicyImporter[DefinitionT, LibraryT](Protocol):
    @abstractmethod
    def preview_manifest(
        self, source: Path, target: Path
    ) -> ImportPreview[DefinitionT]: ...

    @abstractmethod
    def preview_table(
        self, source: Path, identity: str, label: str, target: Path
    ) -> ImportPreview[DefinitionT]: ...

    @abstractmethod
    def apply(self, preview: ImportPreview[DefinitionT]) -> LibraryT: ...
