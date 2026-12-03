"""Stay after a nonnegative reward, otherwise counter the opponent's move."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.base import HistoryPolicy


class WinStayLoseCounterPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        if self._last.own_reward >= 0:
            return self._last.own
        return self._counter(specification, self._last.opponent)
