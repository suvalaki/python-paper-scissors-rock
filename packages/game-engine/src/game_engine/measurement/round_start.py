"""Start each round before requesting its first private action."""

from typing import override

from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import Decision
from game_engine.measurement.rounds import RoundBoundary


class RoundStartParticipant[ObservationT, ActionT](Participant[ObservationT, ActionT]):
    def __init__(
        self, participant: Participant[ObservationT, ActionT], boundary: RoundBoundary
    ) -> None:
        self._participant, self._boundary = participant, boundary

    @override
    def choose(self, observation: ObservationT, /) -> Decision[ActionT]:
        self._boundary.begin()
        return self._participant.choose(observation)
