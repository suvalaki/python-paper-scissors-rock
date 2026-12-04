"""Parse supplied catalogue labels or positions without assuming enum values."""

from collections.abc import Hashable
from typing import override

from game_cli.labels.base import ActionLabels
from game_cli.parsing.base import InputParser
from game_cli.parsing.results import ParsedInput, RejectedInput
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    SelectedAction,
)
from game_engine.domain.state import MatrixObservation


class CatalogueInputParser[ActionT: Hashable](
    InputParser[MatrixObservation[ActionT], ActionT]
):
    def __init__(self, labels: ActionLabels[ActionT]) -> None:
        self._labels = labels

    @override
    def parse(
        self, raw: str, observation: MatrixObservation[ActionT], /
    ) -> ParsedInput[ActionT]:
        if raw == "":
            return CancelledDecision(CancellationReason.INPUT_CLOSED)
        normalized = raw.strip().casefold()
        if normalized in {"q", "quit", "exit"}:
            return CancelledDecision(CancellationReason.REQUESTED)
        for index, action in enumerate(observation.actions, 1):
            if normalized in (
                str(index),
                self._labels.label(action).strip().casefold(),
            ):
                return SelectedAction(action)
        return RejectedInput()
