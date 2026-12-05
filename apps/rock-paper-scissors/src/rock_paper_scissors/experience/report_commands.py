"""Read-only report queries never launch benchmark workers."""

from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import CliPositionalArg

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class ShowReport(ExperienceCommand):
    """Summarize an existing JSON benchmark report without modifying it.

    Example: benchmarks show artifacts/benchmarks/report.json."""

    path: CliPositionalArg[Path] = Field(
        description="Existing supported benchmark report JSON. This command only reads the report."
    )

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(service.show_report(self.path))
