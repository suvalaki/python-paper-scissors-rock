"""The reusable suite exercises generic matrix workloads only."""

from typing import override

from game_benchmarks.profiles.base import BenchmarkSuite


class HeadlessSuite(BenchmarkSuite):
    @property
    @override
    def worker_module(self) -> str:
        return "game_benchmarks.worker"
