"""Validated RecencyWeighted configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic import Field
from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.memory.limits import MAX_WINDOW
from policy_support.settings.base import HistoryPolicySettings
from policy_support.settings.counts import Count
from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder
from recency_weighted_policy.policy import RecencyWeightedPolicy


class RecencyWeightedPolicySettings[ActionT: Hashable](HistoryPolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="RECENCY_WEIGHTED_")
    kind: CliSuppress[Literal["recency-weighted"]] = "recency-weighted"
    window: Count = Field(
        default=20,
        ge=1,
        le=MAX_WINDOW,
        description="Recent opponent moves retained, with greater weight on newer moves. Older moves are forgotten.",
    )

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> RecencyWeightedPolicy[ActionT]:
        return RecencyWeightedPolicyBuilder[ActionT](self.window).build(catalogue, seed)
