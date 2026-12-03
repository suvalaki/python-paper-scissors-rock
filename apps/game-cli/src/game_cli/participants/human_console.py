"""Retry invalid terminal input and convert input endings into cancellation."""

from typing import override

from game_cli.contracts.base import HumanPresentation, TextInput
from game_cli.game import Gesture, Observation
from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    Decision,
    SelectedAction,
)


class HumanConsoleParticipant(Participant[Observation, Gesture]):
    def __init__(self, source: TextInput, view: HumanPresentation[Observation]) -> None:
        self._source = source
        self._view = view

    @override
    def choose(self, observation: Observation, /) -> Decision[Gesture]:
        while True:
            self._view.prompt(observation)
            try:
                raw = self._source.readline()
            except KeyboardInterrupt:
                return CancelledDecision(CancellationReason.INTERRUPTED)
            if raw == "":
                return CancelledDecision(CancellationReason.INPUT_CLOSED)
            normalized = raw.strip().casefold()
            if normalized in {"q", "quit", "exit"}:
                return CancelledDecision(CancellationReason.REQUESTED)
            for index, action in enumerate(observation.actions, 1):
                if normalized in (str(index), action.value):
                    return SelectedAction(action)
            self._view.invalid(raw)
