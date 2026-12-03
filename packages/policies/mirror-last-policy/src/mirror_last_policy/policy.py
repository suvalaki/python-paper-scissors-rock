"""Repeat the opponent's most recently revealed move."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.specification import MatrixSpecification
from policy_support.base import HistoryPolicy


class MirrorLastPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    @override
    def _select(self, specification: MatrixSpecification[ActionT]) -> ActionT:
        return self._last.opponent
