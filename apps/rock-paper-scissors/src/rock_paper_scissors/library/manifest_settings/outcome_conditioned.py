"""ManifestOutcomeConditionedSettings preserves the policy contract with initialization-only sources."""

from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestOutcomeConditionedSettings(
    InitOnlySettings, OutcomeConditionedPolicySettings[Gesture]
):
    """Predicts your next move from what you previously played after your own wins, losses or draws. With no evidence for that outcome, it uses your overall move frequencies. It opens with rock and resets each match."""
