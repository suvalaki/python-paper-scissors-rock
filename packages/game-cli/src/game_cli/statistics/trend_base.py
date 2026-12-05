"""Outcome trend projections preserve the action contract of committed records."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_cli.game import Record
from game_cli.statistics.trends import OutcomeTrend


class OutcomeTrendProjector[ActionT: Hashable](Protocol):
    @abstractmethod
    def accept(self, record: Record[ActionT], /) -> None: ...

    @abstractmethod
    def snapshot(self) -> OutcomeTrend: ...
