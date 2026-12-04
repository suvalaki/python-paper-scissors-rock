"""Delegate calibrated sampling and native result storage to pyperf."""

import sys

from pyperf import Runner

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.registration import register_headless


def main(args: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if args is None else args
    job = BenchmarkJob.model_validate_json(arguments[0])
    runner = Runner(
        program_args=("-m", "game_benchmarks.worker", job.model_dump_json()),
        metadata=job.metadata(),
    )
    runner.parse_args(arguments[1:])
    register_headless(runner, job)


if __name__ == "__main__":
    main()
