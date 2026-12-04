"""Concrete defaults for a self-play experiment assembled by the app."""

from policy_training.settings.experiments import RewardNumber, SelfPlayExperiment
from rps_game_definition.game import STANDARD_GAME
from rps_policy_support.training.defaults import ACTIONS


class RpsSelfPlayExperiment(SelfPlayExperiment):
    actions: tuple[str, ...] = ACTIONS
    rewards: tuple[tuple[RewardNumber, ...], ...] = STANDARD_GAME.rewards
