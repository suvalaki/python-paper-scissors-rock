"""Reconstructible policies declare feedback, ownership and cleanup explicitly."""

from collections.abc import Hashable
from typing import Protocol

from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.state import MatrixObservation
from policy_trajectories.provenance import FactoryRecipe


class ManagedPolicy[ActionT: Hashable](
    FeedbackPolicy[MatrixObservation[ActionT], ActionT], SessionResource, Protocol
):
    """Fixed parameters; private history/RNG is initialized afresh by the factory."""

    @property
    def identity(self) -> object:
        """The underlying owned policy, even when this object is an adapter."""
        ...


class TrajectoryPolicyFactory[ActionT: Hashable](Protocol):
    """Factories own failed construction; successful instances transfer ownership."""

    @property
    def recipe(self) -> FactoryRecipe: ...

    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int
    ) -> ManagedPolicy[ActionT]: ...
