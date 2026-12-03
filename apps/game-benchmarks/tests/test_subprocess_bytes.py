"""Real non-text child output never reaches subprocess text reader threads."""

import subprocess
import sys
from pathlib import Path

import pytest

from game_benchmarks import reporting
from game_benchmarks.errors import BenchmarkDataError

INVALID_OUTPUT = (
    "import os; os.write(1, bytes(range(128, 256))); os.write(2, b'bad output\\xff')"
)


@pytest.mark.filterwarnings("error::pytest.PytestUnhandledThreadExceptionWarning")
def test_git_invalid_child_bytes_are_operational(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = subprocess.check_output

    def invalid_git(
        command: object,
        *,
        cwd: Path,
        stderr: int,
        timeout: int,
        text: bool = False,
    ) -> bytes | str:
        if text:
            return original(
                [sys.executable, "-c", INVALID_OUTPUT],
                cwd=cwd,
                stderr=stderr,
                timeout=timeout,
                text=True,
            )
        return original(
            [sys.executable, "-c", INVALID_OUTPUT],
            cwd=cwd,
            stderr=stderr,
            timeout=timeout,
            text=False,
        )

    monkeypatch.setattr(reporting, "which", lambda name: sys.executable)
    monkeypatch.setattr(subprocess, "check_output", invalid_git)
    with pytest.raises(BenchmarkDataError, match=r"Git.*invalid.*encoding"):
        reporting.git_revision(Path.cwd())
