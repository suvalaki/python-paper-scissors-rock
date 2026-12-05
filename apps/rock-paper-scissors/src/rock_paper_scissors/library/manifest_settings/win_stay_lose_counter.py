"""ManifestWinStayLoseCounterSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings


class ManifestWinStayLoseCounterSettings(
    InitOnlySettings, WinStayLoseCounterPolicySettings[Gesture]
):
    """Repeats its own move after a win or draw. After losing, it counters your last move. It opens with rock and uses only the latest completed round."""
