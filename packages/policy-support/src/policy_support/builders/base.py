"""The matrix-observation and feedback relationship is declared at this boundary."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol, override

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.state import MatrixObservation
from policy_support.base import HistoryPolicy


class FeedbackPolicyBuilder[ActionT: Hashable](Protocol):
    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FeedbackPolicy[MatrixObservation[ActionT], ActionT]: ...


class HistoryPolicyBuilder[ActionT: Hashable](FeedbackPolicyBuilder[ActionT], Protocol):
    @override
    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> HistoryPolicy[ActionT]: ...
