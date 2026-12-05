"""Manifest settings for the packaged PPO policy."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_ppo_policy.settings import RpsPpoPolicySettings


class ManifestPpoSettings(InitOnlySettings, RpsPpoPolicySettings):
    """Uses the greedy actor of a PPO-trained network to choose a move from its last eight rounds. Training used a cycling opponent. Its weights stay fixed during the match."""
