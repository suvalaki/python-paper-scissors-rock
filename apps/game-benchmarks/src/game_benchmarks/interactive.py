"""Profile real terminal gameplay without mixing timing reports into game output."""

import sys

from pydantic import BaseModel, ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.reporting import operation_reports
from game_benchmarks.schemas import OperationReport
from game_benchmarks.settings import InteractiveSettings
from game_cli.assembly import build_game
from game_cli.opponents.random import RandomOpponentSettings
from game_cli.participants.timed_input import TimedInput
from game_cli.rendering.timed_output import TimedOutput
from game_cli.settings import PlayCommand
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, FailedSession
from game_engine.domain.players import PlayerPair
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer


class InteractiveReport(BaseModel):
    completed_rounds: int
    operations: list[OperationReport]


def _run(args: list[str] | None) -> int:
    settings = CliApp.run(InteractiveSettings, cli_args=args)
    timings = BoundedTimings()
    timer = OperationTimer(SystemClock(), timings)
    play = timer.measure(
        Operation.CONFIGURATION,
        lambda: PlayCommand(
            rounds=settings.rounds,
            seed=settings.seed,
            random=RandomOpponentSettings(),
            fixed=None,
        ),
    )
    plan = timer.measure(
        Operation.ASSEMBLY,
        lambda: build_game(
            play,
            RandomOpponentSettings(),
            TimedInput(sys.stdin, timer),
            TimedOutput(sys.stdout, timer),
        ),
    )
    result = MeasuredSession(
        plan, timer, PlayerPair(Operation.HUMAN_DECISION, Operation.POLICY_DECISION)
    ).run()
    report = InteractiveReport(
        completed_rounds=result.outcome.progress.completed_rounds,
        operations=operation_reports(timings),
    )
    settings.output.parent.mkdir(parents=True, exist_ok=True)
    settings.output.write_text(
        report.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    if isinstance(result.outcome, FailedSession) or result.diagnostics:
        return 1
    if (
        isinstance(result.outcome, CancelledSession)
        and result.outcome.reason is CancellationReason.INTERRUPTED
    ):
        return 130
    return 0


def main(args: list[str] | None = None) -> int:
    try:
        return _run(args)
    except (SettingsError, ValidationError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as exc:
        print(f"Profile error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
