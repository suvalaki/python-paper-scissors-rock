"""Measure console assembly through the same callbacks as application gameplay."""

import io
from typing import override

from game_benchmarks.application import application_timings as measure_console
from game_benchmarks.profiles.base import ConsoleProfile
from game_benchmarks.telemetry import BenchmarkTelemetry
from game_cli.callbacks.events import ConsoleStage
from game_cli.contracts.base import TextInput
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.measurement.aggregates import BoundedTimings
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture


class DiscardingOutput:
    def write(self, text: str, /) -> int:
        return len(text)

    def flush(self) -> None:
        pass


def configure_game(
    telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage], rounds: int, seed: int
) -> tuple[GameApplication, PlayCommand]:
    application = GameApplication(callbacks=telemetry.callbacks)
    command = application.configure(
        [
            "play",
            "--rounds",
            str(rounds),
            "--seed",
            str(seed),
            "random",
            "--seed",
            str(seed),
        ]
    )
    return application, command


class RockPaperScissorsProfile(ConsoleProfile[Gesture]):
    @override
    def configure(
        self,
        telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage],
        rounds: int,
        seed: int,
    ) -> tuple[GameApplication, PlayCommand]:
        return configure_game(telemetry, rounds, seed)

    @override
    def input(self, rounds: int) -> TextInput:
        return io.StringIO("rock\n" * rounds)


def application_timings(rounds: int, seed: int, sample_limit: int) -> BoundedTimings:
    return measure_console(RockPaperScissorsProfile(), rounds, seed, sample_limit)
