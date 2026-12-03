"""Resources registered with a runtime are closed after session delivery."""

from abc import abstractmethod
from typing import Protocol


class SessionResource(Protocol):
    """Only explicitly owned resources participate in cleanup."""

    @abstractmethod
    def close(self) -> None: ...
