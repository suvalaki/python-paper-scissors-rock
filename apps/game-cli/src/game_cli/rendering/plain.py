"""Render canonical results without maintaining a second score."""

from typing import override

from game_cli.contracts.base import ConsolePresentation, TextOutput
from game_cli.game import Event, Gesture, Observation, Record
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    FailedSession,
    RecordedProgress,
)
from game_engine.domain.transitions import Transition


class PlainRenderer(ConsolePresentation[Observation, Gesture]):
    def __init__(self, output: TextOutput) -> None:
        self._output = output

    @override
    def prompt(self, observation: Observation, /) -> None:
        choices = ", ".join(
            f"{index}={action.value}"
            for index, action in enumerate(observation.actions, 1)
        )
        self._write(f"Choose {choices} (q to quit): ")

    @override
    def invalid(self, raw: str, /) -> None:
        self._write("Invalid choice. Enter a listed name or number.\n")

    @override
    def render(self, event: Event, /) -> None:
        if isinstance(event, Transition):
            self._write(self._round_text(event))
        else:
            self._write(self._outcome_text(event))

    def _write(self, text: str) -> None:
        self._output.write(text)
        self._output.flush()

    @staticmethod
    def _round_text(record: Record) -> str:
        reward = record.players.first.reward.value
        result = "win" if reward > 0 else "loss" if reward < 0 else "tie"
        return f"Round {record.decision.round_number}: you={record.players.first.action.value}, computer={record.players.second.action.value} -> {result}\n"

    @staticmethod
    def _outcome_text(
        outcome: CompletedSession[Record]
        | CancelledSession[Record]
        | FailedSession[Record],
    ) -> str:
        rounds = outcome.progress.completed_rounds
        if isinstance(outcome, CompletedSession):
            heading = f"Completed {rounds} rounds."
        elif isinstance(outcome, CancelledSession):
            heading = (
                f"Cancelled after {rounds} rounds ({outcome.reason.name.lower()})."
            )
        else:
            heading = f"Failed after {rounds} rounds: {outcome.failure.message}."
        if isinstance(outcome.progress, RecordedProgress):
            scores = outcome.progress.last_record.players.first.after.state.scores
            return f"{heading} Final score: you={scores.first.value:g}, computer={scores.second.value:g}\n"
        return f"{heading} Final score: you=0, computer=0\n"
