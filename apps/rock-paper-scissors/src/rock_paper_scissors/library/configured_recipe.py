"""Configured recipes construct a new instance and explicit feedback each time."""

from dataclasses import dataclass
from typing import override

from game_cli.library.base import PolicyRecipe
from game_cli.library.models import (
    Availability,
    ConfigurationValue,
    Ready,
    RecipeInspection,
)
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.dependency_base import DependencyCheck
from rock_paper_scissors.opponent import build_opponent
from rps_game_definition.game import Gesture


@dataclass(frozen=True, slots=True)
class ConfiguredRecipe(PolicyRecipe[Gesture]):
    settings: OpponentSettings
    dependencies: DependencyCheck

    @property
    @override
    def kind(self) -> str:
        return self.settings.kind

    @override
    def availability(self) -> Availability:
        return self.dependencies.availability()

    @override
    def configuration_values(self) -> tuple[ConfigurationValue, ...]:
        return tuple(
            ConfigurationValue(name, str(value))
            for name, value in self.settings.model_dump(
                mode="json", exclude_none=True
            ).items()
        )

    @override
    def inspect(
        self, specification: MatrixSpecification[Gesture]
    ) -> RecipeInspection[Gesture]:
        return RecipeInspection(self.availability(), tuple(PlayerId))

    @override
    def prepare(
        self,
        specification: MatrixSpecification[Gesture],
        player: PlayerId,
        seed: int | None,
    ) -> ConfiguredOpponent[Gesture]:
        available = self.availability()
        if not isinstance(available, Ready):
            raise ValueError(available.message)
        return build_opponent(self.settings, specification.catalogue, seed)
