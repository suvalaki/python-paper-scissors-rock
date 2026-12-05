"""Nested command groups preserve Pydantic's declared command structure."""

from typing import override

from pydantic_settings import CliSubCommand

from rock_paper_scissors.experience.command_base import ExperienceCommand, resolve_child
from rock_paper_scissors.experience.report_commands import ShowReport
from rock_paper_scissors.experience.results import ExperienceResult
from rock_paper_scissors.experience.service import RpsExperience


class BenchmarkCommands(ExperienceCommand):
    """View saved benchmark reports. No benchmark or training workers run here.

    Example: benchmarks show artifacts/benchmarks/report.json."""

    show: CliSubCommand[ShowReport]

    @override
    def resolve(self, service: RpsExperience) -> ExperienceResult:
        return resolve_child(self, service)
