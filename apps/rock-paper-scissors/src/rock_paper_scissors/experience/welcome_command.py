"""Welcome and game instructions are ordinary queryable application views."""

from typing import override

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class WelcomeCommand(ExperienceCommand):
    """Show the welcome message and suggested commands without starting a match."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(service.welcome())
