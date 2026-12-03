"""Validate the selected action and preserve catalogue compatibility."""

from collections.abc import Hashable
from typing import override

from game_engine.contracts.observations.base import SupportsActions
from game_engine.contracts.policies.base import Policy
from game_engine.domain.choices import ChoiceCatalogue


class FixedPolicy[ActionT: Hashable](Policy[SupportsActions[ActionT], ActionT]):
    """A fixed action belongs to one declared ordered catalogue."""

    def __init__(self, choice: ActionT, catalogue: ChoiceCatalogue[ActionT]) -> None:
        if choice not in catalogue.actions:
            raise ValueError("fixed choice must belong to the declared catalogue")
        self._choice = choice
        self._catalogue = catalogue

    @override
    def choose(self, observation: SupportsActions[ActionT], /) -> ActionT:
        if observation.actions != self._catalogue.actions:
            raise ValueError("observation catalogue does not match the fixed policy")
        return self._choice
