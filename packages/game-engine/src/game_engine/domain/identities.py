"""Nominal identities and closed player identities."""

from dataclasses import dataclass
from enum import Enum, auto
from uuid import UUID

from game_engine.domain.validation import require_count


class PlayerId(Enum):
    """The two participant positions in a session."""

    FIRST = auto()
    SECOND = auto()


@dataclass(frozen=True, slots=True)
class SessionId:
    """Identify a session independently of its transport representation."""

    value: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.value, UUID):
            raise TypeError("session identity must be a UUID")


@dataclass(frozen=True, slots=True)
class DecisionId:
    """Identify one prospective round within a session."""

    session: SessionId
    round_number: int

    def __post_init__(self) -> None:
        require_count(self.round_number, minimum=1, name="round_number")


@dataclass(frozen=True, slots=True)
class SessionContext:
    """Initialization data supplied to an environment at reset."""

    session: SessionId
    seed: int | None = None

    def __post_init__(self) -> None:
        if self.seed is not None:
            require_count(self.seed, minimum=0, name="seed")
