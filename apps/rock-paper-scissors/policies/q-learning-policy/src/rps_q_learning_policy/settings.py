"""The concrete policy settings bind the shared game action identity."""

from q_learning_policy.settings import QLearningPolicySettings
from rps_game_definition.game import Gesture


class RpsQLearningPolicySettings(QLearningPolicySettings[Gesture]):
    """Adaptive QLearning inference for the RPS game instance."""
