"""Resolved shell commands yield text or an explicitly prepared match."""

from dataclasses import dataclass

from game_cli.experience.match import PreparedMatch
from rps_game_definition.game import Gesture


@dataclass(frozen=True, slots=True)
class TextResult:
    text: str


@dataclass(frozen=True, slots=True)
class MatchResult:
    match: PreparedMatch[Gesture]
    pace_seconds: float = 0.0


type ExperienceResult = TextResult | MatchResult
