"""Joint experience retains the driver's factual collection boundary."""

from dataclasses import dataclass

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.transitions import Transition


@dataclass(frozen=True, slots=True)
class MaterializedRound[ObservationT, ActionT]:
    transition: Transition[ObservationT, ActionT]
    boundary: RoundBoundary
