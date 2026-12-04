"""Every measured workload must finish the exact work its evidence claims."""

import io
import sys
import tracemalloc
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import NoReturn

import pytest

from game_benchmarks import history_growth, observed, profiling
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import (
    HeadlessSession,
    Record,
    ScriptedParticipant,
    build_headless,
)
from game_benchmarks.schemas import MemoryPoint
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.telemetry import BenchmarkTelemetry
from game_cli.callbacks.events import ConsoleStage
from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.domain.outcomes import Failure, FailureKind
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.benchmarks import interactive
from rock_paper_scissors.commands import PlayCommand


def memory_workload(output: Path) -> list[MemoryPoint]:
    return history_growth.history_memory(2, 1, 0)


def profile_workload(output: Path) -> None:
    profiling.profile_workload(
        WorkloadSettings(rounds=2, choices=1), output / "run.prof"
    )


@pytest.mark.parametrize("workload", [memory_workload, profile_workload])
def test_workload_rejects_failed_play(
    workload: Callable[[Path], object],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object) -> NoReturn:
        raise RuntimeError("participant unavailable")

    monkeypatch.setattr(ScriptedParticipant, "choose", fail)
    with pytest.raises(BenchmarkError, match="did not complete"):
        workload(tmp_path)
    assert not tracemalloc.is_tracing()
    assert not (tmp_path / "run.prof").exists()


@pytest.mark.parametrize("workload", [memory_workload, profile_workload])
def test_workload_preserves_programming_exceptions_and_releases_instrumentation(
    workload: Callable[[Path], object],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    failure = ValueError("invalid internal state")

    def fail(plan: object) -> NoReturn:
        raise failure

    monkeypatch.setattr(SessionPlan, "run", fail)
    with pytest.raises(ValueError, match="invalid internal state") as caught:
        workload(tmp_path)
    assert caught.value is failure
    assert not tracemalloc.is_tracing()
    assert not (tmp_path / "run.prof").exists()


def test_observed_rejects_wrong_requested_round_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def short(rounds: int, choices: int, seed: int) -> HeadlessSession:
        return build_headless(1, choices, seed)

    monkeypatch.setattr(observed, "build_headless", short)
    with pytest.raises(BenchmarkError, match=r"expected 2 rounds.*completed 1"):
        observed.observed_timings(WorkloadSettings(rounds=2, choices=1))


def test_completed_interactive_profile_rejects_wrong_round_count(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = interactive.configure_game

    def shortened(
        telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage],
        rounds: int,
        seed: int,
    ) -> tuple[GameApplication, PlayCommand]:
        return original(telemetry, 1, seed)

    output = tmp_path / "interactive.json"
    output.write_text("previous evidence", encoding="utf-8")
    monkeypatch.setattr(interactive, "configure_game", shortened)
    monkeypatch.setattr(sys, "stdin", io.StringIO("rock\nrock\n"))
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert interactive.main(["--rounds", "2", "--output", str(output)]) == 1
    assert output.read_text() == "previous evidence"


@pytest.mark.parametrize("workload", [memory_workload, profile_workload])
def test_workload_rejects_wrong_round_count(
    workload: Callable[[Path], object],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def short(rounds: int, choices: int, seed: int) -> HeadlessSession:
        return build_headless(1, choices, seed)

    monkeypatch.setattr(history_growth, "build_headless", short)
    monkeypatch.setattr(profiling, "build_headless", short)
    with pytest.raises(BenchmarkError, match=r"expected 2 rounds.*completed 1"):
        workload(tmp_path)
    assert not tracemalloc.is_tracing()
    assert not (tmp_path / "run.prof").exists()


def with_component_diagnostic(report: RunReport[Record]) -> RunReport[Record]:
    return replace(
        report, diagnostics=(Failure(FailureKind.CLEANUP, "cleanup failed"),)
    )


def with_callback_diagnostic(report: RunReport[Record]) -> RunReport[Record]:
    return replace(
        report,
        callback_diagnostics=CallbackDiagnostics(
            (Failure(FailureKind.CALLBACK, "observer failed"),),
        ),
    )


@pytest.mark.parametrize("workload", [memory_workload, profile_workload])
@pytest.mark.parametrize(
    "corrupt", [with_component_diagnostic, with_callback_diagnostic]
)
def test_workload_rejects_diagnostic_reports(
    workload: Callable[[Path], object],
    corrupt: Callable[[RunReport[Record]], RunReport[Record]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = corrupt(build_headless(2, 1, 0).plan.run())

    def damaged(plan: object) -> RunReport[Record]:
        return report

    monkeypatch.setattr(SessionPlan, "run", damaged)
    with pytest.raises(BenchmarkError, match="diagnostic"):
        workload(tmp_path)
    assert not tracemalloc.is_tracing()
    assert not (tmp_path / "run.prof").exists()
