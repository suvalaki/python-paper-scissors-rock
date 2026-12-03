"""Finite immutable action catalogues and indexed choice identities."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class ChoiceId:
    """A non-negative choice identity interpreted by its catalogue."""

    index: int

    def __post_init__(self) -> None:
        require_count(self.index, minimum=0, name="choice index")


@dataclass(frozen=True, slots=True)
class ChoiceCatalogue[ActionT: Hashable]:
    """A non-empty, ordered set of declared actions."""

    actions: tuple[ActionT, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.actions, tuple):
            raise TypeError("actions must be an immutable tuple")
        if not self.actions:
            raise ValueError("a choice catalogue must not be empty")
        if len(set(self.actions)) != len(self.actions):
            raise ValueError("choice identities must be unique")
