"""Codecs preserve a declared message shape across bytes."""

from abc import abstractmethod
from typing import Protocol


class MessageCodec[MessageT](Protocol):
    """Encode and validate the same message type in both directions."""

    @abstractmethod
    def encode(self, message: MessageT, /) -> bytes: ...

    @abstractmethod
    def decode(self, frame: bytes, /) -> MessageT:
        """Reject invalid frames rather than returning an untyped payload."""
        ...
