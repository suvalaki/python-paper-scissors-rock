"""The concrete app binds dataset collection to its catalogue and reward matrix."""

from policy_training.settings.base import RewardNumber
from policy_training.settings.dataset import DatasetExperiment
from rps_game_definition.game import STANDARD_GAME
from rps_policy_support.training.defaults import ACTIONS


class RpsDatasetExperiment(DatasetExperiment):
    actions: tuple[str, ...] = ACTIONS
    rewards: tuple[tuple[RewardNumber, ...], ...] = STANDARD_GAME.rewards
