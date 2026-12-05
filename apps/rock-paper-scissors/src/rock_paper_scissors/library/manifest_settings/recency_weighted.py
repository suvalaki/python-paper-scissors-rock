"""ManifestRecencyWeightedSettings preserves the policy contract with initialization-only sources."""

from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestRecencyWeightedSettings(
    InitOnlySettings, RecencyWeightedPolicySettings[Gesture]
):
    """Best responds to your recent moves, giving newer moves greater weight inside the configured window. It opens with rock, forgets moves outside the window and resets its evidence each match."""
