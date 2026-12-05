"""Assemble and complete a headless session with direct history access."""

from dataclasses import dataclass
from typing import override

from game_benchmarks.headless import build_headless
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.validation import Workload, require_completed
from game_benchmarks.workloads.base import BenchmarkWorkload


@dataclass(frozen=True)
class PlainWorkload(BenchmarkWorkload):
    settings: WorkloadSettings

    @override
    def __call__(self) -> None:
        session = build_headless(
            self.settings.rounds, self.settings.choices, self.settings.seed
        )
        require_completed(session.plan.run(), self.settings.rounds, Workload.SCALAR)
        session.store.tail(self.settings.history_window)
