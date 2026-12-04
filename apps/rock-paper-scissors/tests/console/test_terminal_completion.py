"""The shared process boundary respects process control and injected streams."""

import io
import os
import sys
from typing import Never

import pytest

from game_cli.terminal import finish_terminal, run_terminal, write_diagnostic
from rock_paper_scissors.cli import main


def test_successful_help_leaves_captured_streams_intact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = io.StringIO()
    errors = io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(sys, "stderr", errors)
    assert main(["--help"]) == 0
    assert "usage:" in output.getvalue()
    assert errors.getvalue() == ""
    assert sys.stdout is output and sys.stderr is errors
    assert not output.closed and not errors.closed


class FailedFlush:
    def write(self, text: str, /) -> int:
        return len(text)

    def flush(self) -> None:
        raise OSError("flush unavailable")


@pytest.mark.parametrize("exit_code", [0, 1, 2, 130])
def test_failed_injected_flush_preserves_existing_failure(
    monkeypatch: pytest.MonkeyPatch, exit_code: int
) -> None:
    stream = FailedFlush()

    def unexpected_descriptor_mutation(*args: object, **kwargs: object) -> Never:
        pytest.fail("injected streams must not change process descriptors")

    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        terminal.setattr(os, "dup2", unexpected_descriptor_mutation)
        assert finish_terminal(exit_code) == (exit_code or 1)
        assert sys.stdout is stream


def test_diagnostic_flush_failure_is_best_effort(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = FailedFlush()
    monkeypatch.setattr(sys, "stderr", stream)
    write_diagnostic("original failure")
    assert sys.stderr is stream


def test_closed_injected_streams_preserve_original_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = io.StringIO()
    stream.close()
    monkeypatch.setattr(sys, "stdout", stream)
    monkeypatch.setattr(sys, "stderr", stream)
    write_diagnostic("original failure")
    assert finish_terminal(2) == 2
    assert sys.stdout is stream and sys.stderr is stream


@pytest.mark.parametrize("exit_code", [None, 0, 2, 130, "requested failure"])
def test_explicit_system_exit_is_preserved(exit_code: int | str | None) -> None:
    def requested_exit() -> Never:
        raise SystemExit(exit_code)

    expected = exit_code if isinstance(exit_code, int) else int(exit_code is not None)
    assert run_terminal(requested_exit) == expected


def test_generator_exit_still_propagates() -> None:
    def closed_generator() -> Never:
        raise GeneratorExit

    with pytest.raises(GeneratorExit):
        run_terminal(closed_generator)
