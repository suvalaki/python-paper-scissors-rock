"""Typed policy assembly remains independent of the consuming application."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_engine.contracts.observations.base import SupportsActions
from game_engine.contracts.policies.base import Policy
from game_engine.domain.choices import ChoiceCatalogue


class PolicyBuilder[ActionT: Hashable](Protocol):
    """The session seed is a fallback for stochastic policy configuration."""

    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> Policy[SupportsActions[ActionT], ActionT]: ...
