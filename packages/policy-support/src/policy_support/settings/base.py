"""Shared settings contract preserves the concrete catalogue/action relationship."""

from abc import ABC, abstractmethod
from collections.abc import Hashable

from pydantic_settings import BaseSettings, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.base import HistoryPolicy


class HistoryPolicySettings[ActionT: Hashable](BaseSettings, ABC):
    model_config = SettingsConfigDict(extra="forbid", frozen=True)

    @abstractmethod
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> HistoryPolicy[ActionT]: ...
