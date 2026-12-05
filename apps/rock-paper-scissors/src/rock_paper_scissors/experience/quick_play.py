"""Named, random, direct and spectator requests share explicit match results."""

from typing import override

from pydantic import Field

from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import MatchResult
from rock_paper_scissors.experience.service import RpsExperience


class QuickPlay(ExperienceCommand):
    """Play until exit against one randomly selected available library policy."""

    seed: int | None = Field(
        default=None,
        ge=0,
        description="Nonnegative seed for repeatable selection of one available named library opponent. That opponent stays for the whole continuous match.",
    )

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        return MatchResult(service.quick_match(seed=self.seed))
