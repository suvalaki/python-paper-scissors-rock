"""Explicit lifecycle for one exclusively owned collection environment."""

from enum import Enum, auto


class BridgeStatus(Enum):
    NEW = auto()
    READY = auto()
    FINISHED = auto()
    FAULTED = auto()
    CLOSED = auto()
