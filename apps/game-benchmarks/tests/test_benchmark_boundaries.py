"""Benchmark failures remain operational and leave caller instrumentation untouched."""

import subprocess
import tracemalloc
from pathlib import Path
from typing import NoReturn

import pytest
from pydantic import ValidationError

from game_benchmarks import cli, reporting, session_overhead
from game_benchmarks.errors import (
    BenchmarkError,
    BenchmarkProcessError,
    child_diagnostic,
)
from game_benchmarks.history_growth import history_memory
from game_benchmarks.schemas import SessionSample, StartupPhases
from game_benchmarks.settings import BenchmarkSettings


def test_startup_timeout_is_an_operational_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timeout(*args: object, **kwargs: object) -> NoReturn:
        raise subprocess.TimeoutExpired("probe", 30, stderr=b"probe stalled\n")

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(
        BenchmarkProcessError, match=r"startup.*timed out.*probe stalled"
    ):
        session_overhead.startup_samples(1)


def test_startup_exit_includes_concise_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise subprocess.CalledProcessError(7, "probe", stderr="probe rejected\ninputs")

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(
        BenchmarkProcessError, match=r"startup.*7.*probe rejected inputs"
    ):
        session_overhead.startup_samples(1)


def test_malformed_child_data_is_not_configuration_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def malformed(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(["probe"], 0, stdout="not JSON", stderr="")

    def run(settings: BenchmarkSettings, root: Path) -> NoReturn:
        session_overhead.startup_samples(1)
        raise AssertionError("invalid startup data was accepted")

    monkeypatch.setattr(subprocess, "run", malformed)
    monkeypatch.setattr(cli, "run_suite", run)
    assert cli.main(["--output", str(tmp_path / "report.json")]) == 1
    error = capsys.readouterr().err
    assert "Benchmark error:" in error
    assert "startup" in error
    assert "Configuration error:" not in error


def test_git_timeout_is_bounded_and_operational(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timeout(*args: object, **kwargs: object) -> NoReturn:
        assert kwargs.get("timeout") == 10
        assert kwargs.get("stderr") == subprocess.PIPE
        raise subprocess.TimeoutExpired("git", 10, stderr="repository busy")

    monkeypatch.setattr(reporting, "which", lambda name: "git")
    monkeypatch.setattr(subprocess, "check_output", timeout)
    with pytest.raises(BenchmarkProcessError, match=r"Git.*timed out.*repository busy"):
        reporting.git_revision(Path.cwd())


def test_git_exit_is_operational(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise subprocess.CalledProcessError(128, "git", stderr="not a repository")

    monkeypatch.setattr(reporting, "which", lambda name: "git")
    monkeypatch.setattr(subprocess, "check_output", fail)
    with pytest.raises(BenchmarkProcessError, match=r"Git.*128.*not a repository"):
        reporting.git_revision(Path.cwd())


def test_memory_probe_preserves_preexisting_tracing() -> None:
    tracemalloc.start(7)
    allocation = bytearray(1024)
    try:
        with pytest.raises(BenchmarkError, match=r"tracemalloc.*already active"):
            history_memory(1, 1, 0)
        assert tracemalloc.is_tracing()
        assert tracemalloc.get_traceback_limit() == 7
        assert tracemalloc.get_object_traceback(allocation) is not None
    finally:
        tracemalloc.stop()


def test_child_diagnostic_is_bounded_and_single_line() -> None:
    diagnostic = child_diagnostic(b"child failed\n" + b"x" * 2000 + b"\xff")
    assert diagnostic.startswith(": child failed ")
    assert len(diagnostic) == 514
    assert "\n" not in diagnostic


@pytest.mark.parametrize(
    "failure",
    [
        subprocess.TimeoutExpired("probe", 30, stderr=b"stalled"),
        subprocess.CalledProcessError(7, "probe", stderr="failed"),
    ],
)
def test_startup_process_errors_exit_without_traceback(
    failure: subprocess.SubprocessError,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise failure

    def run(settings: BenchmarkSettings, root: Path) -> NoReturn:
        session_overhead.startup_samples(1)
        raise AssertionError("process failure was accepted")

    monkeypatch.setattr(subprocess, "run", fail)
    monkeypatch.setattr(cli, "run_suite", run)
    assert cli.main(["--output", str(tmp_path / "report.json")]) == 1
    error = capsys.readouterr().err
    assert error.startswith("Benchmark error: startup probe")
    assert "Traceback" not in error


@pytest.mark.parametrize("invalid", [-1, True, "1", 1.5])
def test_startup_metadata_rejects_invalid_nanoseconds(invalid: object) -> None:
    with pytest.raises(ValidationError):
        StartupPhases.model_validate(
            {
                "imports_wall_ns": invalid,
                "configuration_wall_ns": 0,
                "assembly_wall_ns": 0,
                "total_cpu_ns": 0,
            }
        )


@pytest.mark.parametrize("invalid", [-1, True, "1", 1.5])
def test_session_metadata_rejects_invalid_nanoseconds(invalid: object) -> None:
    with pytest.raises(ValidationError):
        SessionSample.model_validate(
            {
                "wall_ns": invalid,
                "cpu_ns": 0,
                "completed_rounds": 0,
                "first_score": 0.0,
                "second_score": 0.0,
            }
        )
