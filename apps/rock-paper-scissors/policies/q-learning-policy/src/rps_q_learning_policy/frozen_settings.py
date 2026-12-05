"""Portable frozen tables keep the concrete game's action type."""

from q_learning_policy.frozen_settings import FrozenQLearningPolicySettings
from rps_game_definition.game import Gesture


class RpsFrozenQLearningPolicySettings(FrozenQLearningPolicySettings[Gesture]):
    """Frozen QLearning inference for the RPS game instance."""
