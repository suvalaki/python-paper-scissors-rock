"""Register shared matrix workloads without prescribing a concrete app."""

from pyperf import Runner

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.workloads.observed import ObservedWorkload
from game_benchmarks.workloads.plain import PlainWorkload


def register_headless(runner: Runner, job: BenchmarkJob) -> None:
    runner.bench_func("headless_plain", PlainWorkload(job.workload))
    runner.bench_func("headless_callbacks", ObservedWorkload(job.workload))
