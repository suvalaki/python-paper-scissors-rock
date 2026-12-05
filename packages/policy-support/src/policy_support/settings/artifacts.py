"""Shared file/budget fields, without selecting a concrete policy algorithm."""

from pathlib import Path

from pydantic import Field

from policy_support.settings.base import FeedbackPolicySettings
from policy_support.settings.counts import Count
from policy_support.tabular.limits import TableLimits


class TableArtifactSettings[ActionT: str](FeedbackPolicySettings[ActionT]):
    path: Path = Field(
        description="Exported inference-table JSON. Saved lookback, precision and compatible game/player metadata are authoritative."
    )
    max_states: Count = Field(
        default=100_000,
        ge=1,
        description="Maximum saved table states accepted by the loader.",
    )
    max_entries: Count = Field(
        default=1_000_000,
        ge=1,
        description="Maximum saved state/action cells accepted by the loader.",
    )
    max_bytes: Count = Field(
        default=64 * 1024 * 1024,
        ge=1,
        description="Maximum table storage accepted, in bytes.",
    )

    def limits(self) -> TableLimits:
        return TableLimits(self.max_states, self.max_entries, self.max_bytes)
