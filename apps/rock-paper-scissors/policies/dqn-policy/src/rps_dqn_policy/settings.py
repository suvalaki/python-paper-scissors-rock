"""Build one frozen DQN opponent for a new session."""

from typing import Literal, override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.base import HistoryPolicy
from policy_support.settings.base import HistoryPolicySettings
from rps_game_definition.game import Gesture


class RpsDqnPolicySettings(HistoryPolicySettings[Gesture]):
    kind: Literal["dqn-pretrained"] = "dqn-pretrained"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[Gesture], seed: int | None = None
    ) -> HistoryPolicy[Gesture]:
        try:
            from rps_dqn_policy.builder import build_policy
        except ModuleNotFoundError as error:
            if error.name not in {
                "torch",
                "deep_q_policy",
                "deep_q_policy.torch",
                "neural_policy_support.torch",
            }:
                raise
            raise ValueError(
                "Install rps-dqn-policy[learning] to use this pretrained opponent."
            ) from error
        return build_policy(catalogue)
