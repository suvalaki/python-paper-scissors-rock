"""Presentation models describe participants independently of a frontend."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.game import Outcome, Record
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_engine.domain.players import PlayerPair


@dataclass(frozen=True, slots=True)
class Welcome:
    title: str
    introduction: str
    actions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Instructions:
    title: str
    rules: tuple[str, ...]
    controls: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class HumanIdentity:
    label: str = "You"


@dataclass(frozen=True, slots=True)
class PolicyIdentity:
    id: str
    label: str
    kind: str


type ParticipantIdentity = HumanIdentity | PolicyIdentity


@dataclass(frozen=True, slots=True)
class MatchInformation:
    title: str
    participants: PlayerPair[ParticipantIdentity]
    duration: str
    seed: int | None


@dataclass(frozen=True, slots=True)
class SessionSummary[ActionT: Hashable]:
    information: MatchInformation
    outcome: Outcome[ActionT]
    statistics: SessionStatistics[ActionT] | StatisticsUnavailable
    recent: tuple[Record[ActionT], ...]
