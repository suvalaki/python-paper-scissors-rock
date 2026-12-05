"""Playback states carry the structure needed to grant individual rounds."""

from dataclasses import dataclass

from game_engine.domain.decisions import CancellationReason
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class Running:
    pass


@dataclass(frozen=True, slots=True)
class Paused:
    pass


@dataclass(frozen=True, slots=True)
class Stepping:
    permits: int

    def __post_init__(self) -> None:
        require_count(self.permits, minimum=1, name="step permits")


@dataclass(frozen=True, slots=True)
class Stopped:
    reason: CancellationReason = CancellationReason.REQUESTED


type PlaybackState = Running | Paused | Stepping | Stopped
