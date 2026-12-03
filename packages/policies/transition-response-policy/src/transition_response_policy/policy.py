"""Forecast a first-order opponent action transition, back off to frequencies."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.memory.cumulative_frequency import CumulativeHistoryPolicy
from policy_support.sample import RoundSample


class TransitionResponsePolicy[ActionT: Hashable](CumulativeHistoryPolicy[ActionT]):
    @override
    def _reset(self) -> None:
        super()._reset()
        self._transitions = [[0] * len(self._counts) for _ in self._counts]
        self._previous_move: int | None = None

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        super()._record(sample)
        move = self._catalogue.actions.index(sample.opponent)
        if self._previous_move is not None:
            self._transitions[self._previous_move][move] += 1
        self._previous_move = move

    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        counts = self._transitions[self._catalogue.actions.index(self._last.opponent)]
        return self._respond(specification, counts if any(counts) else self._counts)
