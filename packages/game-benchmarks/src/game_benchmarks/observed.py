"""A fresh, validated callback workload shared by timing and diagnostics."""

from dataclasses import replace
from functools import partial

from game_benchmarks.headless import build_headless
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.telemetry import BenchmarkTelemetry, session_counts
from game_benchmarks.validation import Workload, require_completed
from game_engine.contracts.middleware.models import (
    RuntimeStage,
    SessionScope,
)
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation
from game_engine.middleware.callbacks import CallbackMiddleware


def observed_timings(workload: WorkloadSettings) -> BoundedTimings:
    session = build_headless(workload.rounds, workload.choices, workload.seed)
    telemetry = BenchmarkTelemetry(workload.sample_limit, RuntimeStageLabeler())
    plan = replace(session.plan, callbacks=telemetry.callbacks)
    require_completed(plan.run(), workload.rounds, Workload.SCALAR)
    middleware = CallbackMiddleware[RuntimeStage](telemetry.callbacks)
    middleware.call(
        RuntimeStage.HISTORY_READ,
        SessionScope(plan.context.session),
        partial(session.store.tail, workload.history_window),
    )
    expected = session_counts(workload.rounds)
    expected.update(
        {
            Operation.POLICY_DECISION: 2 * workload.rounds,
            Operation.FEEDBACK: 2 * (workload.rounds + 2),
        }
    )
    expected[Operation.HISTORY_READ] += 1
    telemetry.require_counts(expected)
    return telemetry.timings
