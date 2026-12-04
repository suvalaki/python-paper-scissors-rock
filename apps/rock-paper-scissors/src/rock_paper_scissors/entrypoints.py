"""Advertised optional commands explain which application extra is required."""

from enum import StrEnum
from importlib.util import find_spec

from game_cli.terminal import run_terminal, write_diagnostic


class AppExtra(StrEnum):
    TUI = "tui"
    TRAINING = "training"
    BENCHMARKS = "benchmarks"


def available(extra: AppExtra) -> bool:
    modules = {
        AppExtra.TUI: ("textual",),
        AppExtra.TRAINING: ("policy_training",),
        AppExtra.BENCHMARKS: ("game_benchmarks", "pyperf"),
    }
    return all(find_spec(name) is not None for name in modules[extra])


def missing(extra: AppExtra) -> int:
    def explain() -> int:
        write_diagnostic(
            f"Install rock-paper-scissors[{extra.value}] to use this command."
        )
        return 2

    return run_terminal(explain)


def tui(args: list[str] | None = None) -> int:
    if not available(AppExtra.TUI):
        return missing(AppExtra.TUI)
    from rock_paper_scissors.tui import main

    return main(args)


def training(args: list[str] | None = None) -> int:
    if not available(AppExtra.TRAINING):
        return missing(AppExtra.TRAINING)
    from rock_paper_scissors.training.cli import main

    return main(args)


def training_benchmark(args: list[str] | None = None) -> int:
    if not available(AppExtra.TRAINING):
        return missing(AppExtra.TRAINING)
    from rock_paper_scissors.training.benchmark import main

    return main(args)


def benchmark(args: list[str] | None = None) -> int:
    if not available(AppExtra.BENCHMARKS):
        return missing(AppExtra.BENCHMARKS)
    from rock_paper_scissors.benchmarks.cli import main

    return main(args)


def diagnose(args: list[str] | None = None) -> int:
    if not available(AppExtra.BENCHMARKS):
        return missing(AppExtra.BENCHMARKS)
    from rock_paper_scissors.benchmarks.diagnostics import main

    return main(args)


def profile(args: list[str] | None = None) -> int:
    if not available(AppExtra.BENCHMARKS):
        return missing(AppExtra.BENCHMARKS)
    from rock_paper_scissors.benchmarks.interactive import main

    return main(args)
