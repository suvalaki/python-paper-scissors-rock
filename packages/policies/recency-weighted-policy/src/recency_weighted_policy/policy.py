"""A fixed linear age weighting over a bounded window, without sampling."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.memory.windowed_frequency import WindowedHistoryPolicy


class RecencyWeightedPolicy[ActionT: Hashable](WindowedHistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        counts = [0] * len(self._catalogue.actions)
        for age, move in enumerate(reversed(self._moves)):
            counts[move] += self._window - age
        return self._respond(specification, counts)
