"""Preview a constructed definition without modifying the user library."""

from typing import override

from game_cli.experience.policy_creation import PlainPolicyCreationView
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.policy_definition import PolicyDefinition
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture


class PreviewPolicy(PolicyDefinition, ExperienceCommand):
    """Preview a configured opponent and any replacement without changing files.

    Example: policies preview --id short --label "Short memory" sarsa --history 2.
    Shows behavior, validated settings, dependencies and destination.
    Use the same arguments with policies create to save the definition."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        preview = service.policy_creator.preview_entry(
            self.definition(), self.target or service.import_target
        )
        return TextResult(
            PlainPolicyCreationView[Gesture, RpsPolicyEntry]().present(preview)
        )
