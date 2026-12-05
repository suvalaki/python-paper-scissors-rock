"""Save a validated construction recipe through the existing import writer."""

from typing import override

from game_cli.experience.policy_creation import PlainPolicyCreationView
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.policy_definition import PolicyDefinition
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture


class CreatePolicy(PolicyDefinition, ExperienceCommand):
    """Validate and save a named policy recipe in the writable user TOML file.

    Example: policies create --id my-paper --label "My paper" fixed --choice paper.
    Metadata precedes the policy type; its construction options follow it.
    An existing ID replaces that entire definition. Preview first with policies preview.
    Saves settings, not learned values; explicit training exports reusable tables."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        preview = service.policy_creator.preview_entry(
            self.definition(), self.target or service.import_target
        )
        service.apply_import(preview.persistence)
        return TextResult(
            "Saved policy definition.\n"
            + PlainPolicyCreationView[Gesture, RpsPolicyEntry]().present(preview)
        )
