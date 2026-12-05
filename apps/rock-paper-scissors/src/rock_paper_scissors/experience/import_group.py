"""Nested command groups preserve Pydantic's declared command structure."""

from typing import override

from pydantic_settings import CliSubCommand

from rock_paper_scissors.experience.command_base import ExperienceCommand, resolve_child
from rock_paper_scissors.experience.import_manifest import ImportManifest
from rock_paper_scissors.experience.import_table import ImportTable
from rock_paper_scissors.experience.results import ExperienceResult
from rock_paper_scissors.experience.service import RpsExperience


class ImportCommands(ExperienceCommand):
    """Add or replace named opponents in the writable user TOML file.

    Import definitions with: policies import manifest policies.toml.
    Register trained values with: policies import table table.json --id trained --label "Trained SARSA".
    Use policies validate or validate-table first for a preview without writing."""

    manifest: CliSubCommand[ImportManifest]
    table: CliSubCommand[ImportTable]

    @override
    def resolve(self, service: RpsExperience) -> ExperienceResult:
        return resolve_child(self, service)
