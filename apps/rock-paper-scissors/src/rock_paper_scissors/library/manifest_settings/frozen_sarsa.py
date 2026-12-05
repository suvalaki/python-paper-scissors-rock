"""ManifestFrozenSarsaSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings


class ManifestFrozenSarsaSettings(InitOnlySettings, RpsFrozenSarsaPolicySettings):
    """Loads an exported SARSA inference table and chooses greedily from its saved values. Lookback, precision, game and compatible player seat come from the artifact and cannot be overridden here. It tracks round context without learning or modifying the source file."""
