"""A faulted learner needs explicit restore; segment reset cannot clear it."""

from enum import Enum, auto


class BackendStatus(Enum):
    IDLE = auto()
    ACTIVE = auto()
    FAULTED = auto()
