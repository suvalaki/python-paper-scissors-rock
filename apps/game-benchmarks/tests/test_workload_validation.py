"""Every measured workload must finish the exact work its evidence claims."""

import io
import sys
import tracemalloc
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import NoReturn

import pytest

from game_benchmarks import history_growth, interactive, suite
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import (
    HeadlessSession,
    Record,
    ScriptedParticipant,
    build_headless,
)
from game_benchmarks.scalar_rounds import session_sample
from game_benchmarks.schemas import MemoryPoint
from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.telemetry import BenchmarkTelemetry
from game_cli.application import GameApplication
from game_cli.callbacks.events import ConsoleStage
from game_cli.commands.play import PlayCommand
from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.callbacks.events import RuntimeStage
from game_engine.domain.outcomes import Failure, FailureKind
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan


def memory_workload() -> list[MemoryPoint]:
    return history_growth.history_memory(2, 1, 0)


def profile_workload() -> str:
    return suite.profile_workload(BenchmarkSettings(rounds=2, choices=1, repeats=1))


@pytest.mark.parametrize("workload", [memory_workload, profile_workload])
def test_workload_rejects_failed_play(
    workload: Callable[[], object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object) -> NoReturn:
        raise RuntimeError("participant unavailable")

    monkeypatch.setattr(ScriptedParticipant, "choose", fail)
    with pytest.raises(BenchmarkError, match="did not complete"):
        workload()
    assert not tracemalloc.is_tracing()


def test_scalar_sample_rejects_wrong_requested_round_count() -> None:
    session = build_headless(1, 1, 0)
    with pytest.raises(BenchmarkError, match=r"expected 2 rounds.*completed 1"):
        session_sample(session.plan, 2)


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
    workload: Callable[[], object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def short(rounds: int, choices: int, seed: int) -> HeadlessSession:
        return build_headless(1, choices, seed)

    monkeypatch.setattr(history_growth, "build_headless", short)
    monkeypatch.setattr(suite, "build_headless", short)
    with pytest.raises(BenchmarkError, match=r"expected 2 rounds.*completed 1"):
        workload()
    assert not tracemalloc.is_tracing()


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
    workload: Callable[[], object],
    corrupt: Callable[[RunReport[Record]], RunReport[Record]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = corrupt(build_headless(2, 1, 0).plan.run())

    def damaged(plan: object) -> RunReport[Record]:
        return report

    monkeypatch.setattr(SessionPlan, "run", damaged)
    with pytest.raises(BenchmarkError, match="diagnostic"):
        workload()
    assert not tracemalloc.is_tracing()
