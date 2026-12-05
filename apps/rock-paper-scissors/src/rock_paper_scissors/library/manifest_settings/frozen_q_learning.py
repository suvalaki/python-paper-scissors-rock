"""ManifestFrozenQLearningSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings


class ManifestFrozenQLearningSettings(
    InitOnlySettings, RpsFrozenQLearningPolicySettings
):
    """Loads an exported Q-learning inference table and chooses greedily from its saved values. The artifact determines lookback, precision, game and compatible seat. It tracks round context without further learning; the table file stays unchanged."""
