"""Forecast the opponent's next move conditional on their preceding outcome."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.memory.cumulative_frequency import CumulativeHistoryPolicy
from policy_support.sample import Outcome, RoundSample


class OutcomeConditionedPolicy[ActionT: Hashable](CumulativeHistoryPolicy[ActionT]):
    @override
    def _reset(self) -> None:
        super()._reset()
        self._conditional = {outcome: [0] * len(self._counts) for outcome in Outcome}
        self._previous_outcome: Outcome | None = None

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        super()._record(sample)
        if self._previous_outcome is not None:
            index = self._catalogue.actions.index(sample.opponent)
            self._conditional[self._previous_outcome][index] += 1
        self._previous_outcome = Outcome.from_reward(sample.opponent_reward)

    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        counts = self._conditional[Outcome.from_reward(self._last.opponent_reward)]
        return self._respond(specification, counts if any(counts) else self._counts)
