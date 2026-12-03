"""Collect fresh-interpreter startup samples without measuring human input."""

# Only the current interpreter and a fixed local module are executed.
import subprocess  # nosec B404
import sys
from time import perf_counter_ns

from game_benchmarks.schemas import StartupPhases, StartupSample


def startup_samples(repeats: int) -> list[StartupSample]:
    samples: list[StartupSample] = []
    for _ in range(repeats):
        start = perf_counter_ns()
        result = subprocess.run(  # nosec B603
            [sys.executable, "-m", "game_benchmarks.startup_probe"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        duration = perf_counter_ns() - start
        samples.append(
            StartupSample(
                process_wall_ns=duration,
                phases=StartupPhases.model_validate_json(result.stdout),
            )
        )
    return samples
