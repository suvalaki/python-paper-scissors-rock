"""Portable frozen tables keep the concrete game's action type."""

from rps_game_definition.game import Gesture
from sarsa_policy.frozen_settings import FrozenSarsaPolicySettings


class RpsFrozenSarsaPolicySettings(FrozenSarsaPolicySettings[Gesture]):
    """Frozen Sarsa inference for the RPS game instance."""
