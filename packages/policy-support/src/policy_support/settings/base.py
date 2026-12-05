"""Shared settings contract preserves the concrete catalogue/action relationship."""

from abc import ABC, abstractmethod
from collections.abc import Hashable
from typing import override

from pydantic_settings import BaseSettings, SettingsConfigDict

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.state import MatrixObservation
from policy_support.base import HistoryPolicy


class FeedbackPolicySettings[ActionT: Hashable](BaseSettings, ABC):
    model_config = SettingsConfigDict(extra="forbid", frozen=True)

    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FeedbackPolicy[MatrixObservation[ActionT], ActionT]: ...


class HistoryPolicySettings[ActionT: Hashable](FeedbackPolicySettings[ActionT], ABC):
    @override
    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> HistoryPolicy[ActionT]: ...
