"""Best respond to the cumulative empirical opponent distribution."""

from collections.abc import Hashable
from typing import override

from policy_support.base import HistoryPolicy
from policy_support.sample import RoundSample


class CumulativeHistoryPolicy[ActionT: Hashable](HistoryPolicy[ActionT]):
    @override
    def _reset(self) -> None:
        self._counts = [0] * len(self._catalogue.actions)

    @override
    def _record(self, sample: RoundSample[ActionT]) -> None:
        self._counts[self._catalogue.actions.index(sample.opponent)] += 1
