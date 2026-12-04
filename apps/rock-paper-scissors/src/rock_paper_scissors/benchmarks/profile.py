"""The concrete suite adds console and fresh application startup to matrix costs."""

from typing import override

from game_benchmarks.profiles.base import BenchmarkSuite


class RockPaperScissorsSuite(BenchmarkSuite):
    @property
    @override
    def worker_module(self) -> str:
        return "rock_paper_scissors.benchmarks.worker"
