"""Rock-paper-scissors supplies defaults over the reusable training schema."""

from pydantic import Field

from policy_training.settings.experiments import OpponentExperiment, RewardNumber
from policy_training.settings.opponents import OpponentSettings
from rps_game_definition.game import STANDARD_GAME
from rps_policy_support.training.defaults import ACTIONS, standard_opponents


class RpsOpponentExperiment(OpponentExperiment):
    actions: tuple[str, ...] = ACTIONS
    rewards: tuple[tuple[RewardNumber, ...], ...] = STANDARD_GAME.rewards
    opponents: tuple[OpponentSettings, ...] = Field(default_factory=standard_opponents)
