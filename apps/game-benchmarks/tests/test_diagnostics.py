"""Diagnostic evidence and native cProfile artifacts remain independently usable."""

import io
import pstats
import sys
from pathlib import Path
from typing import NoReturn

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_benchmarks import diagnostics
from game_benchmarks.diagnostics import DiagnosticReport
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.json_output import write_snapshot
from game_benchmarks.schemas import MemoryPoint, OperationReport
from game_benchmarks.settings import DiagnosticSettings, WorkloadSettings
from game_engine.measurement.samples import Operation


def test_diagnostic_command_writes_snapshot_and_native_profile(tmp_path: Path) -> None:
    output = tmp_path / "diagnostics.json"
    profile = tmp_path / "profile" / "session.prof"
    assert (
        diagnostics.main(
            [
                "--rounds",
                "3",
                "--choices",
                "1",
                "--sample-limit",
                "2",
                "--history-window",
                "1",
                "--output",
                str(output),
                "--profile",
                str(profile),
            ]
        )
        == 0
    )
    report = DiagnosticReport.model_validate_json(output.read_text(encoding="utf-8"))
    assert report.workload.rounds == 3
    assert report.workload.choices == 1
    summary = io.StringIO()
    pstats.Stats(str(profile), stream=summary).print_stats()
    assert "function calls" in summary.getvalue()
    assert not output.with_suffix(".profile.txt").exists()


def test_diagnostic_command_omits_profile_unless_requested(tmp_path: Path) -> None:
    output = tmp_path / "diagnostics.json"
    assert (
        diagnostics.main(
            [
                "--rounds",
                "1",
                "--choices",
                "1",
                "--output",
                str(output),
            ]
        )
        == 0
    )
    assert list(tmp_path.iterdir()) == [output]


def test_existing_native_profile_preserves_both_previous_artifacts(
    tmp_path: Path,
) -> None:
    output = tmp_path / "diagnostics.json"
    output.write_text("previous diagnostics", encoding="utf-8")
    profile = tmp_path / "session.prof"
    profile.write_bytes(b"previous native profile")
    assert (
        diagnostics.main(
            [
                "--rounds",
                "1",
                "--choices",
                "1",
                "--output",
                str(output),
                "--profile",
                str(profile),
            ]
        )
        == 1
    )
    assert output.read_text(encoding="utf-8") == "previous diagnostics"
    assert profile.read_bytes() == b"previous native profile"


def test_profile_and_snapshot_resolved_aliases_are_configuration_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "evidence.json"
    output.write_text("previous evidence", encoding="utf-8")

    def unexpected(settings: DiagnosticSettings, root: Path) -> NoReturn:
        raise AssertionError("overlapping artifact settings reached diagnostics")

    monkeypatch.setattr(diagnostics, "diagnose", unexpected)
    assert (
        diagnostics.main(
            [
                "--output",
                "nested/../evidence.json",
                "--profile",
                str(output),
            ]
        )
        == 2
    )
    assert "different paths" in capsys.readouterr().err
    assert output.read_text(encoding="utf-8") == "previous evidence"


def test_snapshot_serialization_failure_preserves_prior_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "diagnostics.json"
    output.write_text("previous diagnostics", encoding="utf-8")
    report = DiagnosticReport(
        workload=WorkloadSettings(rounds=1),
        git_revision="revision",
        source_sha256="source",
        operations=[],
        application_operations=[],
        history_memory=[],
    )

    def fail(report: DiagnosticReport, *, indent: int) -> NoReturn:
        raise OSError("serialization failed")

    monkeypatch.setattr(DiagnosticReport, "model_dump_json", fail)
    with pytest.raises(OSError, match="serialization failed"):
        write_snapshot(output, report)
    assert output.read_text(encoding="utf-8") == "previous diagnostics"
    assert list(tmp_path.iterdir()) == [output]


def test_snapshot_failure_keeps_a_completed_independent_native_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "diagnostics.json"
    output.write_text("previous diagnostics", encoding="utf-8")
    profile = tmp_path / "session.prof"

    def fail(output: Path, report: DiagnosticReport) -> NoReturn:
        raise OSError("snapshot publication failed")

    monkeypatch.setattr(diagnostics, "write_snapshot", fail)
    assert (
        diagnostics.main(
            [
                "--rounds",
                "1",
                "--choices",
                "1",
                "--output",
                str(output),
                "--profile",
                str(profile),
            ]
        )
        == 1
    )
    summary = io.StringIO()
    pstats.Stats(str(profile), stream=summary).print_stats()
    assert "function calls" in summary.getvalue()
    assert output.read_text(encoding="utf-8") == "previous diagnostics"


@pytest.mark.parametrize("invalid", [-1, True, "1", 1.5])
def test_memory_metadata_rejects_invalid_measurements(invalid: object) -> None:
    with pytest.raises(ValidationError):
        MemoryPoint.model_validate(
            {
                "rounds": 0,
                "retained_python_bytes": invalid,
                "peak_python_bytes": 0,
            }
        )


@pytest.mark.parametrize("invalid", [-1, True, "1", 1.5])
def test_operation_metadata_rejects_invalid_nanoseconds(invalid: object) -> None:
    with pytest.raises(ValidationError):
        OperationReport.model_validate(
            {
                "operation": Operation.ROUND,
                "count": 1,
                "retained_samples": 1,
                "total_wall_ns": invalid,
                "total_cpu_ns": 0,
                "median_recent_ns": 0,
                "p99_recent_ns": 0,
                "min_ns": 0,
                "max_ns": 0,
            }
        )


def test_diagnostic_failure_survives_closed_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = io.StringIO()
    stream.close()

    def fail(settings: DiagnosticSettings, root: Path) -> NoReturn:
        raise BenchmarkError("telemetry failed")

    monkeypatch.setattr(diagnostics, "diagnose", fail)
    monkeypatch.setattr(sys, "stderr", stream)
    assert diagnostics.main([]) == 1


def test_runtime_diagnostic_settings_failure_is_operational(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(settings: DiagnosticSettings, root: Path) -> NoReturn:
        raise SettingsError("delegated diagnostic configuration failed")

    monkeypatch.setattr(diagnostics, "diagnose", fail)
    assert diagnostics.main([]) == 1
    assert capsys.readouterr().err.startswith("Diagnostic error:")


@pytest.mark.parametrize("failure", [TypeError("bad call"), ValueError("bad value")])
def test_diagnostic_command_preserves_programming_errors(
    failure: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(settings: DiagnosticSettings, root: Path) -> NoReturn:
        raise failure

    monkeypatch.setattr(diagnostics, "diagnose", fail)
    with pytest.raises(type(failure), match=str(failure)) as caught:
        diagnostics.main([])
    assert caught.value is failure
