"""ManifestCumulativeFrequencySettings preserves the policy contract with initialization-only sources."""

from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestCumulativeFrequencySettings(
    InitOnlySettings, CumulativeFrequencyPolicySettings[Gesture]
):
    """Counts all your moves in the current match and chooses the move with the highest expected reward against that distribution. It opens with rock; older evidence keeps its influence until the match ends."""
