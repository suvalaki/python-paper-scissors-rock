"""Benchmark failures remain operational and leave caller instrumentation untouched."""

import subprocess
import tracemalloc
from pathlib import Path
from typing import NoReturn

import pytest

from game_benchmarks import reporting
from game_benchmarks.errors import (
    BenchmarkError,
    BenchmarkProcessError,
    child_diagnostic,
)
from game_benchmarks.history_growth import history_memory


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
