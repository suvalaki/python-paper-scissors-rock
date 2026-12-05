"""Manifest and inference-table imports have distinct typed commands."""

from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import CliPositionalArg

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import PolicyId


class ImportTable(ExperienceCommand):
    """Register a trained inference-table JSON as a named frozen opponent.

    Example: policies import table artifacts/table.json --id trained --label "Trained SARSA".
    Validates game, algorithm and player seat. Does not train or copy learned values into TOML."""

    source: CliPositionalArg[Path] = Field(
        description="Existing exported inference-table JSON; not a resumable training checkpoint."
    )
    identity: PolicyId = Field(
        alias="id",
        description="Stable library ID to register, such as trained-sarsa. Use this ID with play.",
    )
    label: str = Field(
        min_length=1,
        description="Human-readable display name. Quote names with spaces.",
    )
    target: Path | None = Field(
        default=None,
        description="Writable destination TOML; defaults to --library.user-file (policies.local.toml). Existing IDs are replaced.",
    )

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        preview = service.preview_table(
            self.source, self.identity, self.label, self.target
        )
        service.apply_import(preview)
        return TextResult(
            "Imported saved policy table.\n" + service.describe_import(preview)
        )
