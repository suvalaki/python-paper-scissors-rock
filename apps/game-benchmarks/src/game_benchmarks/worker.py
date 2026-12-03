"""Delegate calibrated sampling and native result storage to pyperf."""

import sys

from pyperf import Runner

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.workloads.console import ConsoleWorkload
from game_benchmarks.workloads.observed import ObservedWorkload
from game_benchmarks.workloads.plain import PlainWorkload


def main(args: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if args is None else args
    job = BenchmarkJob.model_validate_json(arguments[0])
    runner = Runner(
        program_args=("-m", "game_benchmarks.worker", job.model_dump_json()),
        metadata=job.metadata(),
    )
    runner.parse_args(arguments[1:])
    runner.bench_func("headless_plain", PlainWorkload(job.workload))
    runner.bench_func("headless_callbacks", ObservedWorkload(job.workload))
    runner.bench_func("console_callbacks", ConsoleWorkload(job.workload))
    runner.bench_command(
        "startup", [sys.executable, "-m", "game_benchmarks.startup_probe"]
    )


if __name__ == "__main__":
    main()
