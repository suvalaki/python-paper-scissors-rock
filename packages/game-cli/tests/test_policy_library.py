"""A non-text action type exercises the reusable named-policy contracts."""

from dataclasses import dataclass
from enum import IntEnum
from typing import override
from uuid import uuid4

import pytest

from fixed_policy.settings import FixedPolicySettings
from game_cli.library.base import PolicyRecipe
from game_cli.library.catalogue import ResolvedPolicyLibrary
from game_cli.library.models import (
    ConfigurationValue,
    LibraryEntry,
    ManifestOrigin,
    Ready,
    RecipeInspection,
)
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId, SessionContext, SessionId
from game_engine.domain.specification import MatrixSpecification
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules


class Direction(IntEnum):
    NORTH = 10
    EAST = 20
    SOUTH = 30
    WEST = 40


@dataclass(frozen=True, slots=True)
class DirectionRecipe(PolicyRecipe[Direction]):
    action: Direction

    @property
    @override
    def kind(self) -> str:
        return "fixed"

    @override
    def availability(self) -> Ready:
        return Ready()

    @override
    def configuration_values(self) -> tuple[ConfigurationValue, ...]:
        return (ConfigurationValue("choice", self.action.name),)

    @override
    def inspect(
        self, specification: MatrixSpecification[Direction]
    ) -> RecipeInspection[Direction]:
        return RecipeInspection(Ready(), tuple(PlayerId))

    @override
    def prepare(
        self,
        specification: MatrixSpecification[Direction],
        player: PlayerId,
        seed: int | None,
    ) -> ConfiguredOpponent[Direction]:
        return ConfiguredOpponent(
            FixedPolicySettings[Direction](choice=self.action).build(
                specification.catalogue, seed
            ),
            (),
        )


def test_four_choice_integer_enum_library_preserves_actions() -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue(tuple(Direction)),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
    )
    entry = LibraryEntry(
        "east", "East", "", ManifestOrigin("Test"), DirectionRecipe(Direction.EAST)
    )
    library = ResolvedPolicyLibrary(specification, (entry,))
    assert library.select_random(seed=17) is entry
    assert library.describe("east").configuration == (
        ConfigurationValue("choice", "EAST"),
    )
    observation = (
        MatrixEnvironment(ZeroSumMatrixRules(specification))
        .reset(SessionContext(SessionId(uuid4())))
        .first
    )
    assert (
        library.prepare("east", PlayerId.FIRST).policy.choose(observation)
        is Direction.EAST
    )
    with pytest.raises(ValueError, match="unique"):
        ResolvedPolicyLibrary(specification, (entry, entry))
    with pytest.raises(ValueError, match="no available"):
        ResolvedPolicyLibrary[Direction](specification, ()).select_random()
