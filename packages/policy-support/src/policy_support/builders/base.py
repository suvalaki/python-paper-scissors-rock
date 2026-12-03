"""The matrix-observation and feedback relationship is declared at this boundary."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.base import HistoryPolicy


class HistoryPolicyBuilder[ActionT: Hashable](Protocol):
    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> HistoryPolicy[ActionT]: ...
