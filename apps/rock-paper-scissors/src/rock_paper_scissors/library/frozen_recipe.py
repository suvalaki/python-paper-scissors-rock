"""Saved recipes preflight exact game/player identity before constructing a policy."""

from dataclasses import dataclass
from typing import override

from game_cli.library.base import PolicyRecipe
from game_cli.library.models import (
    Availability,
    ConfigurationValue,
    Invalid,
    Ready,
    RecipeInspection,
    SavedTableDescription,
    Unavailable,
)
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.artifacts.models import InferenceArtifact
from policy_support.artifacts.tables import load_catalogue_table
from policy_support.artifacts.text import TextActions
from policy_support.tabular.parameters import Algorithm
from rock_paper_scissors.library.manifest import FrozenSettings
from rock_paper_scissors.opponent import build_opponent
from rps_game_definition.game import Gesture


@dataclass(frozen=True, slots=True)
class FrozenRecipe(PolicyRecipe[Gesture]):
    settings: FrozenSettings
    algorithm: Algorithm

    @property
    @override
    def kind(self) -> str:
        return self.settings.kind

    @override
    def availability(self) -> Availability:
        if not self.settings.path.is_file():
            return Unavailable(f"Saved table does not exist: {self.settings.path}")
        return Ready()

    @override
    def configuration_values(self) -> tuple[ConfigurationValue, ...]:
        return tuple(
            ConfigurationValue(name, str(value))
            for name, value in self.settings.model_dump(mode="json").items()
        )

    def _artifact(
        self, specification: MatrixSpecification[Gesture]
    ) -> InferenceArtifact[Gesture]:
        artifact = load_catalogue_table(
            self.settings.path,
            specification.catalogue,
            TextActions[Gesture](),
            self.settings.limits(),
        )
        if artifact.algorithm is not self.algorithm:
            raise ValueError(
                "saved table algorithm differs from the configured frozen policy"
            )
        if artifact.table.metadata.specification != specification:
            raise ValueError(
                "saved table game/reward metadata is incompatible with this game"
            )
        return artifact

    @override
    def inspect(
        self, specification: MatrixSpecification[Gesture]
    ) -> RecipeInspection[Gesture]:
        available = self.availability()
        if not isinstance(available, Ready):
            return RecipeInspection(available, ())
        try:
            artifact = self._artifact(specification)
        except (OSError, UnicodeError, ValueError) as error:
            return RecipeInspection(Invalid(str(error)), ())
        metadata = artifact.table.metadata
        shape = metadata.shape
        summary = SavedTableDescription(
            specification.catalogue.actions,
            metadata.player,
            shape.history_length,
            shape.state_count,
            shape.choice_count,
            shape.precision,
            artifact.algorithm,
        )
        return RecipeInspection(Ready(), (metadata.player,), summary)

    @override
    def prepare(
        self,
        specification: MatrixSpecification[Gesture],
        player: PlayerId,
        seed: int | None,
    ) -> ConfiguredOpponent[Gesture]:
        inspection = self.inspect(specification)
        if not isinstance(inspection.availability, Ready):
            raise ValueError(inspection.availability.message)
        if player not in inspection.positions:
            raise ValueError(
                f"saved table is incompatible with the {player.name.lower()} seat"
            )
        return build_opponent(self.settings, specification.catalogue, seed)
