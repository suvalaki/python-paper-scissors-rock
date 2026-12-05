"""Resolved shell commands yield text or an explicitly prepared match."""

from dataclasses import dataclass
from typing import Literal

from game_cli.experience.match import PreparedMatch
from game_cli.report_output import ReportFormat
from rps_game_definition.game import Gesture

type WatchLogLevel = Literal["turns", "results"]


@dataclass(frozen=True, slots=True)
class TextResult:
    text: str


@dataclass(frozen=True, slots=True)
class MatchResult:
    match: PreparedMatch[Gesture]
    pace_seconds: float = 0.0
    log_level: WatchLogLevel = "turns"
    format: ReportFormat = "text"


type ExperienceResult = TextResult | MatchResult
