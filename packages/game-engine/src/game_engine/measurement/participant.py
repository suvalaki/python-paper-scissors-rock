"""Time policy execution separately from human waiting."""

from typing import override

from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import Decision
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedParticipant[ObservationT, ActionT](Participant[ObservationT, ActionT]):
    def __init__(
        self,
        participant: Participant[ObservationT, ActionT],
        timer: OperationTimer,
        operation: Operation,
    ) -> None:
        self._participant, self._timer, self._operation = participant, timer, operation

    @override
    def choose(self, observation: ObservationT, /) -> Decision[ActionT]:
        return self._timer.measure(
            self._operation, lambda: self._participant.choose(observation)
        )
