"""Preserve process results when terminal output becomes unavailable."""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from io import IOBase, StringIO
from typing import TYPE_CHECKING, override

if TYPE_CHECKING:
    from collections.abc import Callable, Generator
    from typing import TextIO


class ClosedTerminalError(OSError):
    """An attempted write targeted an already closed standard output stream."""


class _ClosedOutput(StringIO):
    def __init__(self) -> None:
        super().__init__()
        self.close()

    @override
    def write(self, text: str, /) -> int:
        raise ClosedTerminalError("terminal output is closed")

    @override
    def flush(self) -> None:
        raise ClosedTerminalError("terminal output is closed")


def _closed_output(stream: TextIO | None) -> _ClosedOutput | None:
    return _ClosedOutput() if isinstance(stream, IOBase) and stream.closed else None


@contextmanager
def _guard_closed_outputs() -> Generator[None]:
    """Process entrypoints own standard streams; this guard is not thread safe.

    Framework help writers can leak ValueError for a closed stream. Guard only
    those streams so their attempted writes raise a dedicated I/O error, while
    application ValueError remains a programming error even with closed output.
    """
    output, errors = sys.stdout, sys.stderr
    guarded_output, guarded_errors = _closed_output(output), _closed_output(errors)
    try:
        if guarded_output is not None:
            sys.stdout = guarded_output
        if guarded_errors is not None:
            sys.stderr = guarded_errors
        yield
    finally:
        if guarded_output is not None:
            sys.stdout = output
        if guarded_errors is not None:
            sys.stderr = errors


def _silence_failed_standard_stream(stream: TextIO) -> None:
    """Redirect only a failed original standard descriptor before shutdown flushes."""
    if stream is not sys.__stdout__ and stream is not sys.__stderr__:
        return
    try:
        descriptor = stream.fileno()
        if descriptor not in (1, 2):
            return
        replacement = os.open(os.devnull, os.O_WRONLY)
        if replacement == descriptor:
            # Opening devnull can itself restore an already closed descriptor.
            return
        try:
            os.dup2(replacement, descriptor)
        finally:
            os.close(replacement)
    except (OSError, ValueError):
        # Terminal recovery is best effort and cannot replace the original result.
        return


def write_diagnostic(message: str) -> None:
    """Write a best-effort diagnostic without letting output replace its result."""
    stream = sys.stderr
    if stream is None:
        return
    try:
        stream.write(message + "\n")
        stream.flush()
    except (OSError, UnicodeError, ValueError):
        _silence_failed_standard_stream(stream)


def finish_terminal(exit_code: int) -> int:
    """Flush now so interpreter shutdown cannot turn a handled error into 120."""
    output_failed = False
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        if isinstance(stream, IOBase) and stream.closed:
            # Some closed in-memory streams still accept flush as a no-op.
            output_failed = True
            continue
        try:
            stream.flush()
        except (OSError, UnicodeError, ValueError):
            output_failed = True
            _silence_failed_standard_stream(stream)
    return exit_code or int(output_failed)


def run_terminal(action: Callable[[], int]) -> int:
    """Handle intentional process control and flush before returning to sys.exit."""
    with _guard_closed_outputs():
        try:
            exit_code = action()
        except ClosedTerminalError as exc:
            write_diagnostic(f"Terminal error: {exc}")
            exit_code = 1
        except KeyboardInterrupt:
            exit_code = 130
        except SystemExit as exc:
            if exc.code is None:
                exit_code = 0
            elif isinstance(exc.code, int):
                exit_code = exc.code
            else:
                write_diagnostic(str(exc.code))
                exit_code = 1
    return finish_terminal(exit_code)
