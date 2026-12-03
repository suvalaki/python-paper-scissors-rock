"""Validated MirrorLast configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from mirror_last_policy.builder import MirrorLastPolicyBuilder
from mirror_last_policy.policy import MirrorLastPolicy
from policy_support.settings.base import HistoryPolicySettings


class MirrorLastPolicySettings[ActionT: Hashable](HistoryPolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="MIRROR_LAST_")
    kind: CliSuppress[Literal["mirror-last"]] = "mirror-last"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> MirrorLastPolicy[ActionT]:
        return MirrorLastPolicyBuilder[ActionT]().build(catalogue, seed)
