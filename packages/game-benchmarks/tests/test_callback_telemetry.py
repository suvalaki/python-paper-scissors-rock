"""Missing callback evidence is an operational failure, never a plausible report."""

import io
import sys
from pathlib import Path

import pytest

from game_benchmarks.diagnostics import main as diagnose
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.observed import observed_timings
from game_benchmarks.settings import WorkloadSettings
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.samples import Operation, Timing
from rock_paper_scissors.benchmarks.application import application_timings
from rock_paper_scissors.benchmarks.interactive import main as profile_play


@pytest.fixture
def missing_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    original = BoundedTimings.record

    def record(timings: BoundedTimings, sample: Timing, /) -> None:
        if sample.operation is not Operation.RESET:
            original(timings, sample)

    monkeypatch.setattr(BoundedTimings, "record", record)


def test_application_rejects_incomplete_telemetry(missing_reset: None) -> None:
    with pytest.raises(BenchmarkError, match=r"telemetry.*reset"):
        application_timings(2, 42, 2)


def test_observed_rejects_incomplete_telemetry(missing_reset: None) -> None:
    settings = WorkloadSettings(rounds=2, choices=2)
    with pytest.raises(BenchmarkError, match=r"telemetry.*reset"):
        observed_timings(settings)


def test_diagnostic_preserves_previous_report_on_incomplete_telemetry(
    missing_reset: None,
    tmp_path: Path,
) -> None:
    output = tmp_path / "diagnostics.json"
    output.write_text("previous evidence", encoding="utf-8")
    assert diagnose(["--rounds", "2", "--output", str(output)]) == 1
    assert output.read_text(encoding="utf-8") == "previous evidence"


def test_interactive_preserves_previous_report_on_incomplete_telemetry(
    missing_reset: None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "profile.json"
    output.write_text("previous evidence", encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.StringIO("rock\nq\n"))
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert profile_play(["--rounds", "3", "--output", str(output)]) == 1
    assert output.read_text() == "previous evidence"


@pytest.fixture
def faulted_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    original = BoundedTimings.record

    def record(timings: BoundedTimings, sample: Timing, /) -> None:
        if sample.operation is Operation.RESET:
            raise OSError("timing sink unavailable")
        original(timings, sample)

    monkeypatch.setattr(BoundedTimings, "record", record)


def test_application_rejects_faulted_telemetry(faulted_reset: None) -> None:
    with pytest.raises(BenchmarkError, match="telemetry failed"):
        application_timings(2, 42, 2)


def test_observed_rejects_faulted_telemetry(faulted_reset: None) -> None:
    with pytest.raises(BenchmarkError):
        observed_timings(WorkloadSettings(rounds=2, choices=2))


def test_diagnostic_preserves_previous_report_on_faulted_telemetry(
    faulted_reset: None,
    tmp_path: Path,
) -> None:
    output = tmp_path / "diagnostics.json"
    output.write_text("previous evidence", encoding="utf-8")
    assert diagnose(["--rounds", "2", "--output", str(output)]) == 1
    assert output.read_text(encoding="utf-8") == "previous evidence"


def test_interactive_preserves_previous_report_on_faulted_telemetry(
    faulted_reset: None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "profile.json"
    output.write_text("previous evidence", encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.StringIO("rock\nq\n"))
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert profile_play(["--rounds", "3", "--output", str(output)]) == 1
    assert output.read_text() == "previous evidence"


def test_application_rejects_unfinished_callback_span(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from game_cli.callbacks.events import ConsoleStage
    from game_engine.callbacks.events import (
        OperationEvent,
        OperationFinished,
        RuntimeNotification,
    )
    from game_engine.contracts.middleware.models import RuntimeStage
    from game_engine.measurement.callback import TimingCallback

    original = TimingCallback[RuntimeStage | ConsoleStage].on_event

    def ignore_finish(
        callback: TimingCallback[RuntimeStage | ConsoleStage],
        event: OperationEvent[RuntimeStage | ConsoleStage] | RuntimeNotification,
        /,
    ) -> None:
        if (
            isinstance(event, OperationFinished)
            and event.invocation.stage is RuntimeStage.RESET
        ):
            return
        original(callback, event)

    monkeypatch.setattr(TimingCallback, "on_event", ignore_finish)
    with pytest.raises(BenchmarkError, match="unfinished operations"):
        application_timings(2, 42, 2)
