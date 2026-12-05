"""ManifestTransitionResponseSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture
from transition_response_policy.settings import TransitionResponsePolicySettings


class ManifestTransitionResponseSettings(
    InitOnlySettings, TransitionResponsePolicySettings[Gesture]
):
    """Learns which move you tend to play after each of your previous moves, then best responds to that forecast. Unseen transitions fall back to overall move frequencies. It opens with rock and resets each match."""
