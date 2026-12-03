"""Concrete empirical-distribution response with shared memory primitives."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.memory.cumulative_frequency import CumulativeHistoryPolicy


class CumulativeFrequencyPolicy[ActionT: Hashable](CumulativeHistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        return self._respond(specification, self._counts)
