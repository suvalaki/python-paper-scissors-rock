"""Collect workload metadata and independent time, memory, startup, and profile evidence."""

import cProfile
import io
import os
import platform
import pstats
import sys
from importlib.metadata import version
from pathlib import Path

from game_benchmarks.application import application_timings
from game_benchmarks.headless import build_headless
from game_benchmarks.history_growth import history_memory
from game_benchmarks.reporting import (
    git_revision,
    operation_reports,
    source_fingerprint,
)
from game_benchmarks.scalar_rounds import scalar_samples
from game_benchmarks.schemas import BenchmarkReport, VersionInfo
from game_benchmarks.session_overhead import startup_samples
from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.validation import Workload, require_completed


def run_suite(settings: BenchmarkSettings, root: Path) -> BenchmarkReport:
    plain, measured, timings, ratio = scalar_samples(settings)
    application_rounds = min(settings.rounds, 1000)
    application = application_timings(
        application_rounds, settings.seed, settings.sample_limit
    )
    return BenchmarkReport(
        git_revision=git_revision(root),
        source_sha256=source_fingerprint(root),
        python=sys.version,
        platform=platform.platform(),
        machine=platform.machine(),
        logical_cpus=os.cpu_count(),
        versions=[
            VersionInfo(package=name, version=version(name))
            for name in (
                "game-engine",
                "game-cli",
                "game-benchmarks",
                "pydantic-settings",
                "pytest",
                "coverage",
            )
        ],
        rounds=settings.rounds,
        choices=settings.choices,
        repeats=settings.repeats,
        seed=settings.seed,
        sample_limit=settings.sample_limit,
        history_window=settings.history_window,
        warmup="One excluded run per assembly, min(1000, rounds); startup uses fresh interpreters without warmup.",
        storage="Fresh full-session InMemoryHistory; immutable records, bounded tail queries after measured sessions.",
        rendering="NullRenderer for headless samples; PlainRenderer with discarded output for application samples.",
        matrix="Skew-symmetric index difference; application uses standard three-choice game.",
        plain=plain,
        measured=measured,
        instrumentation_wall_ratio=ratio,
        operations=operation_reports(timings),
        application_rounds=application_rounds,
        application_operations=operation_reports(application),
        startup=startup_samples(settings.repeats),
        history_memory=history_memory(settings.rounds, settings.choices, settings.seed),
        limitations=[
            "No numerical acceptance budgets requested; this report is a baseline, not a performance pass/fail claim.",
            "Operation timings are nested and not additive; ROUND includes callback middleware and observer overhead.",
            "Quantiles use the most recent bounded sample window; totals/min/max cover the full measured run.",
            "Human waiting uses scripted input here; matrix-profile-play records real interactive waiting separately.",
            "tracemalloc reports Python allocations, not complete native process memory.",
            "Startup process wall time includes interpreter/import/configuration/assembly/shutdown; phase CPU excludes interpreter bootstrap and report serialization.",
            "Filesystem caches, scheduler noise, and CPU frequency are uncontrolled; plain precedes measured in each paired repetition.",
            "git_revision identifies the base revision; source_sha256 fingerprints workload source/config including uncommitted files, excluding reports.",
        ],
    )


def profile_workload(settings: BenchmarkSettings) -> str:
    session = build_headless(settings.rounds, settings.choices, settings.seed)
    profile = cProfile.Profile()
    profile.enable()
    try:
        report = session.plan.run()
    finally:
        profile.disable()
    require_completed(report, settings.rounds, Workload.PROFILE)
    output = io.StringIO()
    pstats.Stats(profile, stream=output).strip_dirs().sort_stats(
        "cumulative"
    ).print_stats(30)
    return output.getvalue()
