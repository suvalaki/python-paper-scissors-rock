"""Validated OutcomeConditioned configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from outcome_conditioned_policy.builder import OutcomeConditionedPolicyBuilder
from outcome_conditioned_policy.policy import OutcomeConditionedPolicy
from policy_support.settings.base import HistoryPolicySettings


class OutcomeConditionedPolicySettings[ActionT: Hashable](
    HistoryPolicySettings[ActionT]
):
    model_config = SettingsConfigDict(env_prefix="OUTCOME_CONDITIONED_")
    kind: CliSuppress[Literal["outcome-conditioned"]] = "outcome-conditioned"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> OutcomeConditionedPolicy[ActionT]:
        return OutcomeConditionedPolicyBuilder[ActionT]().build(catalogue, seed)
