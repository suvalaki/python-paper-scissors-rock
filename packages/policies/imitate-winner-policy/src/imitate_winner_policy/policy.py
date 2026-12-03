"""Retain a winning/drawing move, copy the opponent's winning move on loss."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.base import HistoryPolicy


class ImitateWinnerPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        return self._last.opponent if self._last.own_reward < 0 else self._last.own
