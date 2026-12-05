"""Terminal failures preserve documented statuses through real process shutdown."""

import io
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic_settings import SettingsError

import rock_paper_scissors.cli as cli


@pytest.fixture(params=("module", "installed"))
def command(request: pytest.FixtureRequest) -> tuple[str, ...]:
    if request.param == "module":
        return (sys.executable, "-m", "rock_paper_scissors")
    executable = "matrix-game.exe" if sys.platform == "win32" else "matrix-game"
    return (str(Path(sys.executable).parent / executable),)


@pytest.fixture
def closed_pipe() -> Iterator[int]:
    reader, writer = os.pipe()
    os.close(reader)
    try:
        yield writer
    finally:
        os.close(writer)


def clean_environment() -> dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(
            ("MATRIX_GAME_", "RANDOM_POLICY_", "FIXED_POLICY_")
        )
    }


@pytest.mark.parametrize(
    "args",
    [("--help",), ("play", "--rounds", "1", "fixed", "--choice", "rock")],
)
def test_closed_stdout_has_failure_status_without_shutdown_warning(
    command: tuple[str, ...], closed_pipe: int, args: tuple[str, ...]
) -> None:
    result = subprocess.run(
        [*command, *args],
        input="paper\n",
        stdout=closed_pipe,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
        timeout=20,
        env=clean_environment(),
    )
    assert result.returncode == 1, result.stderr
    assert "Traceback" not in result.stderr
    assert "Exception ignored" not in result.stderr


def test_closed_stderr_preserves_configuration_status(
    command: tuple[str, ...], closed_pipe: int
) -> None:
    result = subprocess.run(
        [*command, "play", "--rounds", "0", "random"],
        stdout=subprocess.PIPE,
        stderr=closed_pipe,
        text=True,
        check=False,
        timeout=20,
        env=clean_environment(),
    )
    assert result.returncode == 2
    assert result.stdout == ""


def test_both_closed_outputs_preserve_runtime_failure(
    command: tuple[str, ...], closed_pipe: int
) -> None:
    result = subprocess.run(
        [*command, "play", "--rounds", "1", "fixed", "--choice", "rock"],
        input="paper\n",
        stdout=closed_pipe,
        stderr=closed_pipe,
        text=True,
        check=False,
        timeout=20,
        env=clean_environment(),
    )
    assert result.returncode == 1


def test_closed_stdout_descriptor_is_reopened_without_shutdown_warning() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import os\nfrom rock_paper_scissors.cli import main\nos.close(1)\n"
            "raise SystemExit(main(['--help']))",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
        env=clean_environment(),
    )
    assert result.returncode == 1, result.stderr
    assert "Traceback" not in result.stderr
    assert "Exception ignored" not in result.stderr


class FailedOutput:
    def write(self, text: str, /) -> int:
        raise OSError("terminal unavailable")

    def flush(self) -> None:
        raise OSError("terminal unavailable")


def test_diagnostic_failure_does_not_escape_runtime_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("paper\n"))
    monkeypatch.setattr(sys, "stdout", FailedOutput())
    monkeypatch.setattr(sys, "stderr", FailedOutput())
    assert cli.main(["play", "--rounds", "1", "fixed", "--choice", "rock"]) == 1


def test_ascii_diagnostic_failure_preserves_configuration_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = io.BytesIO()
    stream = io.TextIOWrapper(output, encoding="ascii", errors="strict")

    def invalid_configuration(args: list[str] | None) -> None:
        raise SettingsError("invalid choice: \N{SNOWMAN}")

    monkeypatch.setattr(cli, "_execute", invalid_configuration)
    monkeypatch.setattr(sys, "stderr", stream)
    assert cli.main([]) == 2
    assert not stream.closed
    assert stream.errors == "strict"


def test_process_control_is_intentional(monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupted(args: list[str] | None) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "_execute", interrupted)
    assert cli.main([]) == 130


def test_programming_errors_still_propagate(monkeypatch: pytest.MonkeyPatch) -> None:
    def programming_error(args: list[str] | None) -> None:
        raise TypeError("invalid application contract")

    monkeypatch.setattr(cli, "_execute", programming_error)
    with pytest.raises(TypeError, match="invalid application contract"):
        cli.main([])
