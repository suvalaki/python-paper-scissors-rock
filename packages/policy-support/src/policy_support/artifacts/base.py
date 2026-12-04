"""Explicit action representation supplied by the owner of a catalogue."""

from collections.abc import Hashable
from typing import Protocol


class ActionCodec[ActionT: Hashable](Protocol):
    @property
    def identity(self) -> str: ...
    def encode(self, action: ActionT, /) -> str: ...
