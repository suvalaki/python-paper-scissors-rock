"""ManifestQLearningSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_q_learning_policy.settings import RpsQLearningPolicySettings


class ManifestQLearningSettings(InitOnlySettings, RpsQLearningPolicySettings):
    """Learns action values during completed rounds using the best estimated next action value. Lookback counts both players' recent moves and is fixed at construction. Every new match starts untrained; saving a definition persists settings, not learned values. Explicit training exports reusable tables. Larger lookbacks grow the table exponentially."""
