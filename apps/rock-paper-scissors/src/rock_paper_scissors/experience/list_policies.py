"""Library queries resolve through the same service used by the screen views."""

from typing import override

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class ListPolicies(ExperienceCommand):
    """List policy IDs, display names, behavior descriptions and availability.

    Select an ID with play fixed-rock; use policies show ID for resolved settings.
    Includes built-ins and configured user manifests; no policy is trained here."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        return TextResult(service.list_policies())
