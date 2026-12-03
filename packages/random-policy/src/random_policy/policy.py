"""Select from the current finite action set using an injected generator."""

from collections.abc import Hashable
from random import Random
from typing import override

from game_engine.contracts.observations.base import SupportsActions
from game_engine.contracts.policies.base import Policy


class RandomPolicy[ActionT: Hashable](Policy[SupportsActions[ActionT], ActionT]):
    """The observation capability preserves its relationship to the action type."""

    def __init__(self, generator: Random) -> None:
        self._generator = generator

    @override
    def choose(self, observation: SupportsActions[ActionT], /) -> ActionT:
        if not observation.actions:
            raise ValueError("an observation must declare at least one action")
        return self._generator.choice(observation.actions)
