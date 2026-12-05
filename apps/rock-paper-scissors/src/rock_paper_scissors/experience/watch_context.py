"""Watch an existing model consume additional dataset fields inside ordinary RPS."""

from typing import override

from pydantic import Field

from game_cli.report_output import ReportOutputArguments
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import MatchResult, WatchLogLevel
from rock_paper_scissors.experience.service import RpsExperience


class WatchContext(ReportOutputArguments, ExperienceCommand):
    """Watch a named numeric/text model respond to a recorded dataset's RPS opponent."""

    policy: str = "market-two-tower"
    dataset: str | None = None
    start: int = Field(default=0, ge=0)
    rounds: int = Field(default=3, ge=1)
    seed: int | None = Field(default=None, ge=0)
    pace: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    log_level: WatchLogLevel = "turns"

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        match = service.context_match(
            self.policy, self.dataset, self.start, self.rounds, self.seed
        )
        return MatchResult(match, self.pace, self.log_level, self.format)
