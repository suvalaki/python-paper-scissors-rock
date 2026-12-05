"""ManifestCounterLastSettings preserves the policy contract with initialization-only sources."""

from counter_last_policy.settings import CounterLastPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestCounterLastSettings(InitOnlySettings, CounterLastPolicySettings[Gesture]):
    """Plays the best response to your previous move: paper against rock, scissors against paper, or rock against scissors. It opens with rock and resets each match."""
