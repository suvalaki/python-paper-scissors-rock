"""ManifestImitateWinnerSettings preserves the policy contract with initialization-only sources."""

from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestImitateWinnerSettings(
    InitOnlySettings, ImitateWinnerPolicySettings[Gesture]
):
    """Keeps its own move after a win or draw and copies your move after losing. It opens with rock; its private round memory resets for each match."""
