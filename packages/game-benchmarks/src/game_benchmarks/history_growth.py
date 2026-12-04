"""Retained Python memory is measured separately from throughput."""

import gc
import tracemalloc

from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import build_headless
from game_benchmarks.schemas import MemoryPoint
from game_benchmarks.validation import Workload, require_completed


def history_memory(rounds: int, choices: int, seed: int) -> list[MemoryPoint]:
    if tracemalloc.is_tracing():
        raise BenchmarkError(
            "tracemalloc is already active; history memory requires exclusive tracing"
        )
    points: list[MemoryPoint] = []
    for size in sorted({0, min(1000, rounds), rounds}):
        gc.collect()
        tracemalloc.start()
        try:
            session = build_headless(max(1, size), choices, seed)
            if size:
                require_completed(session.plan.run(), size, Workload.HISTORY)
            retained, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        points.append(
            MemoryPoint(
                rounds=size, retained_python_bytes=retained, peak_python_bytes=peak
            )
        )
        del session
    return points
