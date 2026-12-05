"""ManifestFixedSettings preserves the policy contract with initialization-only sources."""

from fixed_policy.settings import FixedPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestFixedSettings(InitOnlySettings, FixedPolicySettings[Gesture]):
    """Always plays the configured rock, paper or scissors. It ignores previous rounds and never learns; useful as a predictable baseline for practicing counters."""
