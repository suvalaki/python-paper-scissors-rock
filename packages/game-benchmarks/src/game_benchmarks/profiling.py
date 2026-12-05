"""A separate native cProfile artifact validates the work it profiles."""

import cProfile
from pathlib import Path

from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import build_headless
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.validation import Workload, require_completed


def profile_workload(settings: WorkloadSettings, output: Path) -> None:
    if output.exists():
        raise BenchmarkError(f"profile already exists: {output}")
    session = build_headless(settings.rounds, settings.choices, settings.seed)
    profile = cProfile.Profile()
    profile.enable()
    try:
        report = session.plan.run()
    finally:
        profile.disable()
    require_completed(report, settings.rounds, Workload.PROFILE)
    output.parent.mkdir(parents=True, exist_ok=True)
    profile.dump_stats(str(output))
