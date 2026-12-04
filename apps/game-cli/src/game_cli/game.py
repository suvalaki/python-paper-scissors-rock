"""The console application's supplied catalogue and reward specification."""

from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.presets.paper_scissors_rock import (
    STANDARD_GAME as STANDARD_GAME,
)
from game_engine.presets.paper_scissors_rock import (
    Gesture as Gesture,
)
from game_engine.runtime.results import RuntimeEvent

type Observation = MatrixObservation[Gesture]
type Record = Transition[Observation, Gesture]
type Event = RuntimeEvent[Observation, Gesture]
