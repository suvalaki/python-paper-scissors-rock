"""Validated TransitionResponse configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.base import HistoryPolicySettings
from transition_response_policy.builder import TransitionResponsePolicyBuilder
from transition_response_policy.policy import TransitionResponsePolicy


class TransitionResponsePolicySettings[ActionT: Hashable](
    HistoryPolicySettings[ActionT]
):
    model_config = SettingsConfigDict(env_prefix="TRANSITION_RESPONSE_")
    kind: CliSuppress[Literal["transition-response"]] = "transition-response"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> TransitionResponsePolicy[ActionT]:
        return TransitionResponsePolicyBuilder[ActionT]().build(catalogue, seed)
