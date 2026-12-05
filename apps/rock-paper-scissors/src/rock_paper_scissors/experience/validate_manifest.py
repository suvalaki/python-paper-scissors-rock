"""Library queries resolve through the same service used by the screen views."""

from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import CliPositionalArg

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class ValidateManifest(ExperienceCommand):
    """Validate named-policy TOML definitions without updating the user manifest."""

    source: CliPositionalArg[Path] = Field(
        description="Named-policy TOML file. Referenced table paths are relative to its directory."
    )
    target: Path | None = Field(
        default=None,
        description="Writable destination TOML; defaults to --library.user-file (policies.local.toml). Existing IDs are replaced.",
    )

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(
            service.describe_import(service.preview_manifest(self.source, self.target))
        )
