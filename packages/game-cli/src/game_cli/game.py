"""The console library targets finite symmetric zero-sum matrix games."""

from collections.abc import Hashable

from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    FailedSession,
)
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RuntimeEvent

type Observation[ActionT: Hashable] = MatrixObservation[ActionT]
type Record[ActionT: Hashable] = Transition[Observation[ActionT], ActionT]
type Event[ActionT: Hashable] = RuntimeEvent[Observation[ActionT], ActionT]
type Outcome[ActionT: Hashable] = (
    CompletedSession[Record[ActionT]]
    | CancelledSession[Record[ActionT]]
    | FailedSession[Record[ActionT]]
)
