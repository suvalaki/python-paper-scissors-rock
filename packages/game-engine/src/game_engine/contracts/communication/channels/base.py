"""Complete-frame communication independent of serialization."""

from abc import abstractmethod
from typing import Protocol


class FrameChannel(Protocol):
    """Move complete frames; stream assembly belongs to the implementation."""

    @abstractmethod
    def send(self, frame: bytes, /) -> None: ...

    @abstractmethod
    def receive(self) -> bytes:
        """Return a complete frame; EOF is an error, not an empty-frame sentinel."""
        ...

    @abstractmethod
    def close(self) -> None: ...
