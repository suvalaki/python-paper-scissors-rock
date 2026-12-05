"""Schedule finite matches in both seat orders through an application's match factory."""

from collections.abc import Callable, Hashable
from io import StringIO
from itertools import permutations
from pathlib import Path

from pydantic import Field, field_validator

from game_cli.experience.match_base import PreparedMatch
from game_cli.experience.results_terminal import ResultsPresentation
from game_cli.experience.state import MatchState
from game_cli.experience.terminal import ExperiencePresentationFactory
from game_cli.report_output import ReportOutputArguments, json_output
from game_cli.round_robin_report import Fixture, RoundRobinReport
from game_cli.sessions.control import PlaybackControl
from game_cli.statistics.models import StatisticsUnavailable
from game_engine.domain.outcomes import CompletedSession
from game_engine.duration.fixed import FixedRounds


class RoundRobinCommand(ReportOutputArguments):
    """Compare named policies in both seat orders using fresh matches."""

    policies: tuple[str, ...] = Field(
        min_length=2, description="Policy IDs, separated by commas."
    )
    rounds: int = Field(default=100, ge=1, description="Rounds per match.")
    repeats: int = Field(default=1, ge=1, description="Matches per seat order.")
    seed: int = Field(
        default=42, ge=0, description="Starting seed, incremented for each repeat."
    )
    output: Path | None = Field(
        default=None, description="Optional path for a new JSON report."
    )

    @field_validator("policies")
    @classmethod
    def distinct_ids(cls, ids: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(ids)) != len(ids):
            raise ValueError("round-robin policy IDs must be distinct")
        return ids

    def tournament[ActionT: Hashable](
        self, prepare: Callable[[str, str, FixedRounds, int], PreparedMatch[ActionT]]
    ) -> RoundRobinReport:
        duration = FixedRounds(self.rounds)
        fixtures = tuple(
            _play(first, second, seed, prepare(first, second, duration, seed))
            for first, second in permutations(self.policies, 2)
            for seed in range(self.seed, self.seed + self.repeats)
        )
        report = RoundRobinReport(rounds=self.rounds, fixtures=fixtures)
        if self.output is not None:
            self.output.parent.mkdir(parents=True, exist_ok=True)
            with self.output.open("x", encoding="utf-8") as stream:
                stream.write(json_output(report))
        return report


def _play[ActionT: Hashable](
    first: str, second: str, seed: int, match: PreparedMatch[ActionT]
) -> Fixture:
    state = MatchState(match.information, match.catalogue, match.history_limit)
    plan = match.build(
        StringIO(),
        StringIO(),
        ExperiencePresentationFactory(match.labels, state, ResultsPresentation),
        PlaybackControl(),
    )
    state.bind(plan.context.session)
    report = plan.run()
    if not isinstance(report.outcome, CompletedSession) or report.diagnostics:
        detail = (
            ", ".join(item.message for item in report.diagnostics)
            or type(report.outcome).__name__
        )
        raise ValueError(f"{first} vs {second} failed: {detail}")
    stats = state.snapshot()
    if isinstance(stats, StatisticsUnavailable):
        raise ValueError(stats.reason)
    a, b = stats.players.first, stats.players.second
    return Fixture(
        first=first,
        second=second,
        seed=seed,
        first_wins=a.wins,
        second_wins=b.wins,
        draws=a.draws,
        first_score=a.score,
        second_score=b.score,
    )
