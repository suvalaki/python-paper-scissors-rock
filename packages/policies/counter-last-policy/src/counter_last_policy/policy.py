"""Best respond to a forecast that the opponent repeats their last move."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.base import HistoryPolicy


class CounterLastPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        return self._counter(specification, self._last.opponent)
