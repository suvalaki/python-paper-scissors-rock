"""ManifestRandomSettings preserves the policy contract with initialization-only sources."""

from random_policy.settings import RandomPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestRandomSettings(InitOnlySettings, RandomPolicySettings[Gesture]):
    """Samples rock, paper or scissors uniformly on each round, independently of past moves. A seed makes the sequence repeatable; it does not learn from you."""
