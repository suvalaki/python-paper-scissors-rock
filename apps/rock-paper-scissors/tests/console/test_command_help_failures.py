"""Shared command boundaries distinguish closed output from programming errors."""

import io
import sys
from collections.abc import Callable
from types import ModuleType
from typing import Never

import pytest

import game_benchmarks.cli as benchmark_cli
import rock_paper_scissors.benchmarks.interactive as profile_cli
import rock_paper_scissors.cli as game_cli

type EntryPoint = Callable[[list[str] | None], int]


def closed_output() -> io.StringIO:
    stream = io.StringIO()
    stream.close()
    return stream


@pytest.mark.parametrize(
    "entrypoint",
    [game_cli.main, benchmark_cli.main, profile_cli.main],
    ids=["game", "benchmark", "profile"],
)
def test_closed_stdout_help_returns_failure(
    monkeypatch: pytest.MonkeyPatch, entrypoint: EntryPoint
) -> None:
    output = closed_output()
    errors = io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(sys, "stderr", errors)
    assert entrypoint(["--help"]) == 1
    assert "Traceback" not in errors.getvalue()
    assert "Exception ignored" not in errors.getvalue()
    assert sys.stdout is output and output.closed
    assert sys.stderr is errors and not errors.closed


@pytest.mark.parametrize(
    "output_factory", [io.StringIO, closed_output], ids=["healthy", "closed"]
)
@pytest.mark.parametrize(
    ("entrypoint", "module", "operation"),
    [
        (game_cli.main, game_cli, "_execute"),
        (benchmark_cli.main, benchmark_cli, "_run"),
        (profile_cli.main, profile_cli, "_run"),
    ],
    ids=["game", "benchmark", "profile"],
)
def test_programming_value_error_propagates_and_streams_are_restored(
    monkeypatch: pytest.MonkeyPatch,
    entrypoint: EntryPoint,
    module: ModuleType,
    operation: str,
    output_factory: Callable[[], io.StringIO],
) -> None:
    failure = ValueError("invalid application contract")

    def programming_error(args: list[str] | None) -> Never:
        raise failure

    output, errors = output_factory(), io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(sys, "stderr", errors)
    monkeypatch.setattr(module, operation, programming_error)
    with pytest.raises(ValueError, match="invalid application contract") as captured:
        entrypoint([])
    assert captured.value is failure
    assert sys.stdout is output and sys.stderr is errors
