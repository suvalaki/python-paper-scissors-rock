"""Gate one participant before either action is chosen for the next round."""

from typing import override

from game_cli.sessions.base import RoundGate
from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import CancelledDecision, Decision


class ControlledParticipant[ObservationT, ActionT](Participant[ObservationT, ActionT]):
    def __init__(
        self, participant: Participant[ObservationT, ActionT], control: RoundGate
    ) -> None:
        self._participant, self._control = participant, control

    @override
    def choose(self, observation: ObservationT, /) -> Decision[ActionT]:
        permission = self._control.wait()
        if isinstance(permission, CancelledDecision):
            return permission
        return self._participant.choose(observation)
