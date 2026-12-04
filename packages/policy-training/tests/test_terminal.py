"""Both entrypoints reuse terminal error handling, including framework help."""

from collections.abc import Callable
from io import StringIO
from typing import override

import pytest

from policy_training.benchmark import main as benchmark_main
from rps_q_learning_policy.entrypoints import legacy_training as main


class BrokenOutput(StringIO):
    @override
    def write(self, text: str, /) -> int:
        raise BrokenPipeError("terminal pipe closed")


@pytest.mark.parametrize("entrypoint", [main, benchmark_main])
def test_closed_configuration_diagnostic(
    entrypoint: Callable[[list[str] | None], int], monkeypatch: pytest.MonkeyPatch
) -> None:
    closed = StringIO()
    closed.close()
    monkeypatch.setattr("sys.stderr", closed)
    assert entrypoint(["--unknown"]) == 2


@pytest.mark.parametrize("entrypoint", [main, benchmark_main])
def test_closed_help_output(
    entrypoint: Callable[[list[str] | None], int], monkeypatch: pytest.MonkeyPatch
) -> None:
    closed = StringIO()
    closed.close()
    monkeypatch.setattr("sys.stdout", closed)
    assert entrypoint(["--help"]) == 1


@pytest.mark.parametrize("entrypoint", [main, benchmark_main])
def test_broken_configuration_output(
    entrypoint: Callable[[list[str] | None], int], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stderr", BrokenOutput())
    assert entrypoint(["--unknown"]) == 2
