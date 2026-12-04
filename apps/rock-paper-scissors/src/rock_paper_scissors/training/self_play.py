"""Concrete defaults for a self-play experiment assembled by the app."""

from policy_training.settings.experiments import RewardNumber, SelfPlayExperiment
from rock_paper_scissors.game import STANDARD_GAME
from rock_paper_scissors.training.defaults import ACTIONS


class RpsSelfPlayExperiment(SelfPlayExperiment):
    actions: tuple[str, ...] = ACTIONS
    rewards: tuple[tuple[RewardNumber, ...], ...] = STANDARD_GAME.rewards
