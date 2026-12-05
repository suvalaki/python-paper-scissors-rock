"""Application-owned policy assembly registers declared feedback capabilities."""

from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.base import FeedbackPolicySettings
from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.game import Gesture


def build_opponent(
    settings: OpponentSettings,
    catalogue: ChoiceCatalogue[Gesture],
    seed: int | None,
) -> ConfiguredOpponent[Gesture]:
    if isinstance(settings, FeedbackPolicySettings):
        policy = settings.build(catalogue, seed)
        return ConfiguredOpponent(policy, (policy,))
    return ConfiguredOpponent(settings.build(catalogue, seed), ())
