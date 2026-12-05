"""Validated ContextMatching configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, Self, override

from pydantic import Field, model_validator
from pydantic_settings import CliSuppress, SettingsConfigDict

from context_matching_policy.builder import ContextMatchingPolicyBuilder
from context_matching_policy.policy import ContextMatchingPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.memory.limits import MAX_WINDOW
from policy_support.settings.base import HistoryPolicySettings
from policy_support.settings.counts import Count


class ContextMatchingPolicySettings[ActionT: Hashable](HistoryPolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="CONTEXT_MATCHING_")
    kind: CliSuppress[Literal["context-matching"]] = "context-matching"
    window: Count = Field(
        default=100,
        ge=2,
        le=MAX_WINDOW,
        description="Completed joint rounds retained for finding repeated contexts and successors.",
    )
    depth: Count = Field(
        default=3,
        ge=1,
        description="Longest context sequence to match; must be smaller than the retained window.",
    )
    minimum_support: Count = Field(
        default=2,
        ge=1,
        description="Observed successors required before trusting a matching context.",
    )

    @model_validator(mode="after")
    def validate_context(self) -> Self:
        if self.depth >= self.window:
            raise ValueError("depth must be smaller than window to retain a successor")
        return self

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> ContextMatchingPolicy[ActionT]:
        return ContextMatchingPolicyBuilder[ActionT](
            self.window, self.depth, self.minimum_support
        ).build(catalogue, seed)
