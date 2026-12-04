"""Base installs get an actionable result from advertised optional commands."""

from collections.abc import Callable

import pytest

from rock_paper_scissors import entrypoints


@pytest.mark.parametrize(
    "command,extra",
    [
        (entrypoints.tui, "tui"),
        (entrypoints.training, "training"),
        (entrypoints.training_benchmark, "training"),
        (entrypoints.benchmark, "benchmarks"),
        (entrypoints.diagnose, "benchmarks"),
        (entrypoints.profile, "benchmarks"),
    ],
)
def test_missing_optional_packages_are_reported_cleanly(
    command: Callable[[list[str] | None], int],
    extra: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(entrypoints, "find_spec", lambda name: None)
    assert command(["--help"]) == 2
    assert capsys.readouterr().err == (
        f"Install rock-paper-scissors[{extra}] to use this command.\n"
    )
