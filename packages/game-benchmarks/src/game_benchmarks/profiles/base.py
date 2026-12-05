"""Reusable workloads declare their application inputs and worker entry points."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_benchmarks.telemetry import BenchmarkTelemetry
from game_cli.application import GameApplication
from game_cli.callbacks.events import ConsoleStage
from game_cli.commands.play import PlayCommand
from game_cli.contracts.base import TextInput
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.measurement.aggregates import BoundedTimings


class ConsoleProfile[ActionT: Hashable](Protocol):
    @abstractmethod
    def configure(
        self,
        telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage],
        rounds: int,
        seed: int,
    ) -> tuple[GameApplication[ActionT], PlayCommand[ActionT]]: ...

    @abstractmethod
    def input(self, rounds: int) -> TextInput: ...


class ApplicationMeasurements(Protocol):
    @abstractmethod
    def __call__(self, rounds: int, seed: int, sample_limit: int) -> BoundedTimings: ...


class BenchmarkSuite(Protocol):
    @property
    @abstractmethod
    def worker_module(self) -> str: ...
