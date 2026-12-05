"""Delegate worker management and result storage to pyperf's public runner."""

# Execute only the current interpreter and our fixed worker module, without a shell.
import subprocess  # nosec B404
import sys
from pathlib import Path

from game_benchmarks.errors import (
    BenchmarkError,
    BenchmarkProcessError,
    ProcessOperation,
)
from game_benchmarks.job import BenchmarkJob
from game_benchmarks.profiles.base import BenchmarkSuite
from game_benchmarks.profiles.headless import HeadlessSuite
from game_benchmarks.reporting import git_revision, source_fingerprint
from game_benchmarks.settings import BenchmarkSettings

_HEADLESS = HeadlessSuite()


def run_benchmarks(
    settings: BenchmarkSettings, root: Path, suite: BenchmarkSuite = _HEADLESS
) -> None:
    output = settings.output.resolve()
    if output.exists():
        raise BenchmarkError(
            f"output already exists: {output}; select a new result file"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    job = BenchmarkJob(
        workload=settings.workload(),
        git_revision=git_revision(root),
        source_sha256=source_fingerprint(root),
    )
    command = [
        sys.executable,
        "-m",
        suite.worker_module,
        job.model_dump_json(),
        "--output",
        str(output),
    ]
    options = (
        ("--processes", settings.processes),
        ("--values", settings.values),
        ("--loops", settings.loops),
        ("--warmups", settings.warmups),
        ("--min-time", settings.min_time),
        ("--timeout", settings.timeout),
    )
    for flag, value in options:
        if value is not None:
            command.extend((flag, str(value)))
    try:
        subprocess.run(command, check=True)  # nosec B603
    except subprocess.CalledProcessError as error:
        raise BenchmarkProcessError.failed(ProcessOperation.PYPERF, error) from error
    except OSError as error:
        raise BenchmarkProcessError(f"pyperf could not start: {error}") from error
