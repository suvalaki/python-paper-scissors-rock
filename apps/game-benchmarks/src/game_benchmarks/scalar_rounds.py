"""Compare equivalent direct and instrumented runtime assemblies."""

from statistics import median
from time import perf_counter_ns, process_time_ns

from game_benchmarks.headless import Record, build_headless
from game_benchmarks.schemas import SessionSample
from game_benchmarks.settings import BenchmarkSettings
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.history import TimedHistory
from game_engine.measurement.samples import Operation
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer


def session_sample(session: RunnableSession[Record]) -> SessionSample:
    wall, cpu = perf_counter_ns(), process_time_ns()
    report = session.run()
    cpu_elapsed, wall_elapsed = process_time_ns() - cpu, perf_counter_ns() - wall
    if not isinstance(report.outcome, CompletedSession) or report.diagnostics:
        raise RuntimeError("benchmark session did not complete cleanly")
    state = report.outcome.progress.last_record.players.first.after.state
    return SessionSample(
        wall_ns=wall_elapsed,
        cpu_ns=cpu_elapsed,
        completed_rounds=state.completed_rounds,
        first_score=state.scores.first.value,
        second_score=state.scores.second.value,
    )


def scalar_samples(
    settings: BenchmarkSettings,
) -> tuple[list[SessionSample], list[SessionSample], BoundedTimings, float]:
    timings = BoundedTimings(settings.sample_limit)
    timer = OperationTimer(SystemClock(), timings)
    operations = PlayerPair(Operation.POLICY_DECISION, Operation.POLICY_DECISION)
    warmup = build_headless(min(1000, settings.rounds), settings.choices, settings.seed)
    warmup.plan.run()
    warmup_measured = build_headless(
        min(1000, settings.rounds), settings.choices, settings.seed
    )
    MeasuredSession(
        warmup_measured.plan,
        OperationTimer(SystemClock(), BoundedTimings(settings.sample_limit)),
        operations,
    ).run()
    plain: list[SessionSample] = []
    measured: list[SessionSample] = []
    for _ in range(settings.repeats):
        direct = build_headless(settings.rounds, settings.choices, settings.seed)
        plain.append(session_sample(direct.plan))
        decorated = build_headless(settings.rounds, settings.choices, settings.seed)
        measured.append(
            session_sample(MeasuredSession(decorated.plan, timer, operations))
        )
        history = TimedHistory(decorated.store, timer)
        for _ in range(min(1000, settings.rounds)):
            history.tail(settings.history_window)
        left, right = plain[-1], measured[-1]
        if (left.completed_rounds, left.first_score, left.second_score) != (
            right.completed_rounds,
            right.first_score,
            right.second_score,
        ):
            raise RuntimeError("instrumentation changed session results")
    ratio = median(item.wall_ns for item in measured) / median(
        item.wall_ns for item in plain
    )
    return plain, measured, timings, ratio
