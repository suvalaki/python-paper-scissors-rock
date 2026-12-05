"""The app composes shared registrations under pyperf's native lifecycle."""

import sys

from pyperf import Runner

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.registration import register_headless
from rock_paper_scissors.benchmarks.console import ConsoleWorkload


def main(args: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if args is None else args
    job = BenchmarkJob.model_validate_json(arguments[0])
    runner = Runner(
        program_args=(
            "-m",
            "rock_paper_scissors.benchmarks.worker",
            job.model_dump_json(),
        ),
        metadata={**job.metadata(), "application": "rock-paper-scissors"},
    )
    runner.parse_args(arguments[1:])
    register_headless(runner, job)
    runner.bench_func("console_callbacks", ConsoleWorkload(job.workload))
    runner.bench_command(
        "startup",
        [sys.executable, "-m", "rock_paper_scissors.benchmarks.startup_probe"],
    )


if __name__ == "__main__":
    main()
