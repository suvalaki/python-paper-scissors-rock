"""Assembly preserves decision and feedback capabilities without runtime probing."""

from dataclasses import dataclass

from game_cli.commands.play import OpponentSettings
from game_cli.game import Gesture, Observation
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.policies.base import Policy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import PolicyFeedback
from policy_support.settings.base import FeedbackPolicySettings


@dataclass(frozen=True, slots=True)
class ConfiguredOpponent:
    policy: Policy[Observation, Gesture]
    feedback: tuple[FeedbackReceiver[PolicyFeedback[Observation, Gesture]], ...]


def build_opponent(
    settings: OpponentSettings,
    catalogue: ChoiceCatalogue[Gesture],
    seed: int | None,
) -> ConfiguredOpponent:
    if isinstance(settings, FeedbackPolicySettings):
        policy = settings.build(catalogue, seed)
        return ConfiguredOpponent(policy, (policy,))
    return ConfiguredOpponent(settings.build(catalogue, seed), ())
