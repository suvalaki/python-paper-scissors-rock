"""ManifestContextMatchingSettings preserves the policy contract with initialization-only sources."""

from context_matching_policy.settings import ContextMatchingPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestContextMatchingSettings(
    InitOnlySettings, ContextMatchingPolicySettings[Gesture]
):
    """Looks for repeated sequences of both players' moves in its retained window. It uses the longest recent context with enough observed successors, backs off to shorter contexts or move frequencies, and opens with rock. Its window resets each match."""
