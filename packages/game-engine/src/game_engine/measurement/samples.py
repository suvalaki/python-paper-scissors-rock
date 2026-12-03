"""Closed operation identities and validated timing records."""

from dataclasses import dataclass
from enum import StrEnum

from game_engine.domain.validation import require_count


class Operation(StrEnum):
    CONFIGURATION = "configuration"
    ASSEMBLY = "assembly"
    RESET = "reset"
    POLICY_DECISION = "policy_decision"
    HUMAN_WAIT = "human_wait"
    HUMAN_DECISION = "human_decision"
    TRANSITION = "transition"
    HISTORY_APPEND = "history_append"
    HISTORY_READ = "history_read"
    FEEDBACK = "feedback"
    RENDER = "render"
    OUTPUT = "output"
    ROUND = "round"
    SESSION = "session"


@dataclass(frozen=True, slots=True)
class Tick:
    wall_ns: int
    cpu_ns: int


@dataclass(frozen=True, slots=True)
class Timing:
    operation: Operation
    wall_ns: int
    cpu_ns: int

    def __post_init__(self) -> None:
        require_count(self.wall_ns, minimum=0, name="wall duration")
        require_count(self.cpu_ns, minimum=0, name="CPU duration")
