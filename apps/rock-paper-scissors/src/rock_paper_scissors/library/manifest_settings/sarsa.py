"""ManifestSarsaSettings preserves the policy contract with initialization-only sources."""

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_sarsa_policy.settings import RpsSarsaPolicySettings


class ManifestSarsaSettings(InitOnlySettings, RpsSarsaPolicySettings):
    """Learns action values during play from completed rounds, using the next action it actually selects. Lookback counts recent moves by both players and is fixed when the policy is constructed. Every new match starts with an untrained table; saving this definition saves settings, not learned values. Use explicit training to export a reusable table. Larger lookbacks grow the table exponentially."""
