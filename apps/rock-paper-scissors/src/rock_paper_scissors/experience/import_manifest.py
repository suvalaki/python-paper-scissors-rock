"""Manifest and inference-table imports have distinct typed commands."""

from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import CliPositionalArg

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class ImportManifest(ExperienceCommand):
    """Validate TOML definitions, then atomically add or replace them in the user file.

    Example: policies import manifest team.toml. Use policies validate team.toml first.
    Relative saved-table paths are resolved from the source manifest directory."""

    source: CliPositionalArg[Path] = Field(
        description="Named-policy TOML file. Referenced table paths are relative to its directory."
    )
    target: Path | None = Field(
        default=None,
        description="Writable destination TOML; defaults to --library.user-file (policies.local.toml). Existing IDs are replaced.",
    )

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        preview = service.preview_manifest(self.source, self.target)
        service.apply_import(preview)
        return TextResult(
            "Imported policy definitions.\n" + service.describe_import(preview)
        )
