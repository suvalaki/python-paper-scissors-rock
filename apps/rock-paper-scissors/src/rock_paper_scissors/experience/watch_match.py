"""Named, random, direct and spectator requests share explicit match results."""

from typing import Self, override

from pydantic import Field, model_validator

from game_cli.report_output import ReportOutputArguments
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.dataset_playback import DatasetArguments
from rock_paper_scissors.experience.results import MatchResult, WatchLogLevel
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.schemas import PolicyId


class WatchMatch(DatasetArguments, ReportOutputArguments, ExperienceCommand):
    """Watch two named policies compete using the normal match runtime.

    Example: watch --first fixed-rock --second fixed-paper --rounds 20 --pace 0.1.
    Recorded opponent: watch --first fixed-paper --dataset docs/examples/fixed-rock.json.
    Use --forever to watch two policies until Ctrl+C. Seats are validated for saved tables.
    --pace is seconds between rounds: 0 is unpaced, 0.01 is one hundredth of a second."""

    first: PolicyId = Field(
        description="First-player policy ID from policies list; saved tables must support the first seat."
    )
    second: PolicyId | None = Field(
        default=None,
        description="Second-player policy ID from policies list; both seats get independent instances.",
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

    @model_validator(mode="after")
    def require_second_seat(self) -> Self:
        if (self.second is None) == (self.dataset is None):
            raise ValueError("choose either --second POLICY or --dataset FILE")
        return self

    @override
    def resolve(self, service: RpsExperience) -> MatchResult:
        if self.second is not None:
            match = service.watch_match(
                self.first, self.second, self.duration(), self.seed
            )
        else:
            match = service.recorded_match(
                self, self.first, self.playback_rounds, self.seed
            )
        return MatchResult(
            match,
            self.pace,
            self.log_level,
            self.format,
        )
