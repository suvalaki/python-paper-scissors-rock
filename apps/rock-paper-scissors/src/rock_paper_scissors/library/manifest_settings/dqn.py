"""Manifest settings for the packaged DQN policy."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_dqn_policy.settings import RpsDqnPolicySettings


class ManifestDqnSettings(InitOnlySettings, RpsDqnPolicySettings):
    """Estimates the value of each move using a deep Q-network trained against a cycling opponent. It plays the highest-valued move and uses the last eight completed rounds."""
