"""Welcome and game instructions are ordinary queryable application views."""

from typing import override

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class InstructionsCommand(ExperienceCommand):
    """Explain the rules, move entry, exit controls and adaptive/frozen opponents."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(service.instructions())
