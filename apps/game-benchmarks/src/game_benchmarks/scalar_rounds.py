"""Compare equivalent direct and callback-instrumented runtime assemblies."""

from dataclasses import replace
from functools import partial
from statistics import median
from time import perf_counter_ns, process_time_ns

from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import Record, build_headless
from game_benchmarks.schemas import SessionSample
from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.telemetry import BenchmarkTelemetry, session_counts
from game_benchmarks.validation import Workload, require_completed
from game_engine.callbacks.events import RuntimeStage, SessionScope
from game_engine.callbacks.middleware import CallbackMiddleware
from game_engine.contracts.sessions.base import RunnableSession
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation


def session_sample(session: RunnableSession[Record], rounds: int) -> SessionSample:
    wall, cpu = perf_counter_ns(), process_time_ns()
    report = session.run()
    cpu_elapsed, wall_elapsed = process_time_ns() - cpu, perf_counter_ns() - wall
    outcome = require_completed(report, rounds, Workload.SCALAR)
    state = outcome.progress.last_record.players.first.after.state
    return SessionSample(
        wall_ns=wall_elapsed,
        cpu_ns=cpu_elapsed,
        completed_rounds=state.completed_rounds,
        first_score=state.scores.first.value,
        second_score=state.scores.second.value,
    )


def _scalar_counts(rounds: int) -> dict[Operation, int]:
    expected = session_counts(rounds)
    expected.update(
        {
            Operation.POLICY_DECISION: 2 * rounds,
            Operation.FEEDBACK: 2 * (rounds + 2),
        }
    )
    return expected


def _warmup(settings: BenchmarkSettings) -> None:
    rounds = min(1000, settings.rounds)
    direct = build_headless(rounds, settings.choices, settings.seed)
    session_sample(direct.plan, rounds)
    observed = build_headless(rounds, settings.choices, settings.seed)
    telemetry = BenchmarkTelemetry(settings.sample_limit, RuntimeStageLabeler())
    session_sample(replace(observed.plan, callbacks=telemetry.callbacks), rounds)
    telemetry.require_counts(_scalar_counts(rounds))


def scalar_samples(
    settings: BenchmarkSettings,
) -> tuple[list[SessionSample], list[SessionSample], BoundedTimings, float]:
    _warmup(settings)
    telemetry = BenchmarkTelemetry(settings.sample_limit, RuntimeStageLabeler())
    middleware = CallbackMiddleware[RuntimeStage](telemetry.callbacks)
    plain: list[SessionSample] = []
    measured: list[SessionSample] = []
    history_queries = min(1000, settings.rounds)
    for repeat in range(1, settings.repeats + 1):
        direct = build_headless(settings.rounds, settings.choices, settings.seed)
        plain.append(session_sample(direct.plan, settings.rounds))
        observed = build_headless(settings.rounds, settings.choices, settings.seed)
        measured.append(
            session_sample(
                replace(observed.plan, callbacks=telemetry.callbacks), settings.rounds
            )
        )
        for _ in range(history_queries):
            middleware.call(
                RuntimeStage.HISTORY_READ,
                SessionScope(observed.plan.context.session),
                partial(observed.store.tail, settings.history_window),
            )
        expected = _scalar_counts(settings.rounds)
        expected[Operation.HISTORY_READ] += history_queries
        telemetry.require_counts(
            {operation: count * repeat for operation, count in expected.items()}
        )
        left, right = plain[-1], measured[-1]
        if (left.completed_rounds, left.first_score, left.second_score) != (
            right.completed_rounds,
            right.first_score,
            right.second_score,
        ):
            raise BenchmarkError("instrumentation changed session results")
    ratio = median(item.wall_ns for item in measured) / median(
        item.wall_ns for item in plain
    )
    return plain, measured, telemetry.timings, ratio
