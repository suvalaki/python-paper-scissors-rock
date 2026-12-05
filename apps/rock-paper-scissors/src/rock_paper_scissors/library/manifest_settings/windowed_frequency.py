"""ManifestWindowedFrequencySettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings


class ManifestWindowedFrequencySettings(
    InitOnlySettings, WindowedFrequencyPolicySettings[Gesture]
):
    """Best responds to the distribution of your most recent moves inside a fixed window. Older moves are forgotten. A window of 1 counters your last move; it opens with rock and resets each match."""
