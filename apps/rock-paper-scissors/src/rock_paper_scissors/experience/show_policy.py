"""Library queries resolve through the same service used by the screen views."""

from typing import override

from pydantic import Field
from pydantic_settings import CliPositionalArg

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import PolicyId


class ShowPolicy(ExperienceCommand):
    """Explain a named policy: behavior, resolved settings, source and availability.

    Example: policies show sarsa-standard. Saved tables also show history and compatible seat."""

    identity: CliPositionalArg[PolicyId] = Field(
        description="Exact library ID from policies list, e.g. fixed-rock or sarsa-standard."
    )

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(service.show_policy(self.identity))
