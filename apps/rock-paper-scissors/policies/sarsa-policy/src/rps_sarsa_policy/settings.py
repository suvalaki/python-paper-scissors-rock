"""The concrete policy settings bind the shared game action identity."""

from rps_game_definition.game import Gesture
from sarsa_policy.settings import SarsaPolicySettings


class RpsSarsaPolicySettings(SarsaPolicySettings[Gesture]):
    """Adaptive Sarsa inference for the RPS game instance."""
