"""Nested command groups preserve Pydantic's declared command structure."""

from typing import override

from pydantic import Field
from pydantic_settings import CliSubCommand

from rock_paper_scissors.experience.command_base import ExperienceCommand, resolve_child
from rock_paper_scissors.experience.create_policy import CreatePolicy
from rock_paper_scissors.experience.import_group import ImportCommands
from rock_paper_scissors.experience.list_policies import ListPolicies
from rock_paper_scissors.experience.preview_policy import PreviewPolicy
from rock_paper_scissors.experience.results import ExperienceResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.experience.show_policy import ShowPolicy
from rock_paper_scissors.experience.validate_manifest import ValidateManifest
from rock_paper_scissors.experience.validate_table import ValidateTable


class PolicyCommands(ExperienceCommand):
    """Browse, configure, validate and import named opponents shared with the TUI.

    Start with policies list, then policies show fixed-rock.
    Preview/create builds a recipe; validate/import reads TOML or saved tables.
    Adaptive recipes start fresh at each match; they do not run offline training."""

    list: CliSubCommand[ListPolicies]
    preview: CliSubCommand[PreviewPolicy]
    create: CliSubCommand[CreatePolicy]
    show: CliSubCommand[ShowPolicy]
    validate_: CliSubCommand[ValidateManifest] = Field(alias="validate")
    validate_table: CliSubCommand[ValidateTable]
    import_: CliSubCommand[ImportCommands] = Field(alias="import")

    @override
    def resolve(self, service: RpsExperience) -> ExperienceResult:
        return resolve_child(self, service)
