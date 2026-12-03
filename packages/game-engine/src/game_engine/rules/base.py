"""Interchangeable reward evaluation over a declared action catalogue."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.specification import MatrixSpecification


class Rules[ActionT: Hashable](Protocol):
    """Evaluate two choices; a concrete matrix strategy is a later component."""

    @property
    @abstractmethod
    def catalogue(self) -> ChoiceCatalogue[ActionT]: ...

    @abstractmethod
    def evaluate(self, choices: PlayerPair[ActionT], /) -> PlayerPair[Reward]: ...


class MatrixRules[ActionT: Hashable](Rules[ActionT], Protocol):
    """Matrix environments publish the same specification their rules evaluate."""

    @property
    @abstractmethod
    def specification(self) -> MatrixSpecification[ActionT]: ...
