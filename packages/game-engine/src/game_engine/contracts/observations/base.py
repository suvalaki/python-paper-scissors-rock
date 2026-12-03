"""Capabilities that policies can explicitly require of observations."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol


class SupportsActions[ActionT: Hashable](Protocol):
    """Expose an immutable finite action catalogue to a compatible policy."""

    @property
    @abstractmethod
    def actions(self) -> tuple[ActionT, ...]: ...
