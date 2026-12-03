"""Interchangeable reward evaluation over a declared action catalogue."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward


class Rules[ActionT: Hashable](Protocol):
    """Evaluate two choices; a concrete matrix strategy is a later component."""

    @property
    @abstractmethod
    def catalogue(self) -> ChoiceCatalogue[ActionT]: ...

    @abstractmethod
    def evaluate(self, choices: PlayerPair[ActionT], /) -> PlayerPair[Reward]: ...
