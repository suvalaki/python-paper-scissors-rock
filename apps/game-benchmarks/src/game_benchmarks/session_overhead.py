"""Collect fresh-interpreter startup samples without measuring human input."""

# Only the current interpreter and a fixed local module are executed.
import subprocess  # nosec B404
import sys
from time import perf_counter_ns

from pydantic import ValidationError

from game_benchmarks.errors import (
    BenchmarkDataError,
    BenchmarkProcessError,
    ProcessOperation,
    child_diagnostic,
)
from game_benchmarks.schemas import StartupPhases, StartupSample


def _startup_sample() -> StartupSample:
    start = perf_counter_ns()
    try:
        result = subprocess.run(  # nosec B603
            [sys.executable, "-m", "game_benchmarks.startup_probe"],
            capture_output=True,
            timeout=30,
            check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise BenchmarkProcessError.timeout(ProcessOperation.STARTUP, exc) from exc
    except subprocess.CalledProcessError as exc:
        raise BenchmarkProcessError.failed(ProcessOperation.STARTUP, exc) from exc
    except OSError as exc:
        raise BenchmarkProcessError(f"startup probe could not start: {exc}") from exc
    duration = perf_counter_ns() - start
    try:
        phases = StartupPhases.model_validate_json(result.stdout)
    except ValidationError as exc:
        raise BenchmarkDataError(
            "startup probe returned invalid timing metadata"
            f"{child_diagnostic(result.stderr)}"
        ) from exc
    return StartupSample(process_wall_ns=duration, phases=phases)


def startup_samples(repeats: int) -> list[StartupSample]:
    return [_startup_sample() for _ in range(repeats)]
