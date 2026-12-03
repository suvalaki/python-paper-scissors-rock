"""Constant-time scalar reward lookup after specification validation."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.errors import InvalidActionError
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.specification import MatrixSpecification
from game_engine.rules.base import MatrixRules


class ZeroSumMatrixRules[ActionT: Hashable](MatrixRules[ActionT]):
    """Index actions once and derive the second reward from the first."""

    def __init__(self, specification: MatrixSpecification[ActionT]) -> None:
        self._specification = specification
        self._indices = {
            action: index
            for index, action in enumerate(specification.catalogue.actions)
        }

    @property
    @override
    def specification(self) -> MatrixSpecification[ActionT]:
        return self._specification

    @property
    @override
    def catalogue(self) -> ChoiceCatalogue[ActionT]:
        return self.specification.catalogue

    @override
    def evaluate(self, choices: PlayerPair[ActionT], /) -> PlayerPair[Reward]:
        try:
            first = self._indices[choices.first]
            second = self._indices[choices.second]
        except (KeyError, TypeError) as exc:
            raise InvalidActionError(
                "action is outside the declared catalogue"
            ) from exc
        reward = self.specification.rewards[first][second]
        return PlayerPair(Reward(reward), Reward(-reward))
