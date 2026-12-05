"""Named, random, direct and spectator requests share explicit match results."""

from typing import override

from pydantic import Field

from game_cli.report_output import ReportOutputArguments
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.duration import DurationArguments
from rock_paper_scissors.experience.results import MatchResult, WatchLogLevel
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import PolicyId


class WatchMatch(DurationArguments, ReportOutputArguments, ExperienceCommand):
    """Watch two named policies compete using the normal match runtime.

    Example: watch --first fixed-rock --second fixed-paper --rounds 20 --pace 0.1.
    Use --forever to watch until Ctrl+C. Seats are validated for saved tables.
    --pace is seconds between rounds: 0 is unpaced, 0.01 is one hundredth of a second."""

    first: PolicyId = Field(
        description="First-player policy ID from policies list; saved tables must support the first seat."
    )
    second: PolicyId = Field(
        description="Second-player policy ID from policies list; both seats get independent instances."
    )
    pace: float = Field(
        default=0.3,
        ge=0,
        allow_inf_nan=False,
        description="Nonnegative delay in seconds between rounds (0 = unpaced, 0.01 = 10 ms, 1 = one second).",
    )
    log_level: WatchLogLevel = Field(
        default="turns",
        description="CLI output: turns prints each round; results prints only final statistics.",
    )

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        return MatchResult(
            service.watch_match(self.first, self.second, self.duration(), self.seed),
            self.pace,
            self.log_level,
            self.format,
        )
