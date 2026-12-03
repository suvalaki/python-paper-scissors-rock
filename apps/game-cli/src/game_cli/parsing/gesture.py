"""Interpret names, numbered choices, and terminal endings as typed decisions."""

from typing import override

from game_cli.game import Gesture, Observation
from game_cli.parsing.base import InputParser
from game_cli.parsing.results import ParsedInput, RejectedInput
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    SelectedAction,
)


class GestureInputParser(InputParser[Observation, Gesture]):
    @override
    def parse(self, raw: str, observation: Observation, /) -> ParsedInput[Gesture]:
        if raw == "":
            return CancelledDecision(CancellationReason.INPUT_CLOSED)
        normalized = raw.strip().casefold()
        if normalized in {"q", "quit", "exit"}:
            return CancelledDecision(CancellationReason.REQUESTED)
        for index, action in enumerate(observation.actions, 1):
            if normalized in (str(index), action.value):
                return SelectedAction(action)
        return RejectedInput()
