"""Action labels are presentation data, independent of identity representation."""

from abc import abstractmethod
from typing import Protocol


class ActionLabels[ActionT](Protocol):
    @abstractmethod
    def label(self, action: ActionT, /) -> str: ...
