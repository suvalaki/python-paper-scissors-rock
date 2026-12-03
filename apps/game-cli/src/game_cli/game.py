"""The console application's supplied catalogue and reward specification."""

from enum import StrEnum

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RuntimeEvent


class Gesture(StrEnum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


STANDARD_GAME = MatrixSpecification(
    ChoiceCatalogue(tuple(Gesture)),
    ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0)),
)

type Observation = MatrixObservation[Gesture]
type Record = Transition[Observation, Gesture]
type Event = RuntimeEvent[Observation, Gesture]
