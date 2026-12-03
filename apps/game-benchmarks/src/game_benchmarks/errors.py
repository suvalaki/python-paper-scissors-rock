"""Typed operational failures at benchmark process and evidence boundaries."""

# Only exception metadata is inspected; this module never starts a process.
import subprocess  # nosec B404
from enum import StrEnum
from typing import Self


class BenchmarkError(RuntimeError):
    """A benchmark operation failed after configuration was accepted."""


class BenchmarkDataError(BenchmarkError):
    """A measurement source returned invalid evidence."""


class ProcessOperation(StrEnum):
    STARTUP = "startup probe"
    GIT = "Git revision metadata"


def child_diagnostic(stderr: str | bytes | None) -> str:
    """Bound diagnostics and collapse child tracebacks to one terminal line."""
    value = (
        stderr.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes)
        else stderr
    )
    message = " ".join((value or "").split())
    return f": {message[:512]}" if message else ""


class BenchmarkProcessError(BenchmarkError):
    """An explicitly bounded metadata subprocess could not complete."""

    @classmethod
    def timeout(
        cls, operation: ProcessOperation, error: subprocess.TimeoutExpired
    ) -> Self:
        return cls(
            f"{operation} timed out after {error.timeout}s"
            f"{child_diagnostic(error.stderr)}"
        )

    @classmethod
    def failed(
        cls, operation: ProcessOperation, error: subprocess.CalledProcessError
    ) -> Self:
        return cls(
            f"{operation} exited with status {error.returncode}"
            f"{child_diagnostic(error.stderr)}"
        )
