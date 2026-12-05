"""A one-sided record is distinct from a complete joint learning transition."""

from collections.abc import Hashable
from typing import Protocol, runtime_checkable


@runtime_checkable
class ActionRecord[ActionT: Hashable](Protocol):
    @property
    def ordinal(self) -> int: ...
    @property
    def action(self) -> ActionT: ...
