"""Benchmark entry points preserve results when terminal streams are unavailable."""

import io
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

import pytest
from pydantic import ValidationError

from game_benchmarks import cli, diagnostics
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.settings import (
    BenchmarkSettings,
    DiagnosticSettings,
    InteractiveSettings,
    WorkloadSettings,
)
from rock_paper_scissors.benchmarks import interactive


@pytest.mark.parametrize(
    "settings",
    [
        WorkloadSettings(),
        BenchmarkSettings(),
        DiagnosticSettings(),
        InteractiveSettings(),
    ],
)
def test_validated_benchmark_settings_are_frozen(
    settings: WorkloadSettings | InteractiveSettings,
) -> None:
    with pytest.raises(ValidationError, match="frozen"):
        settings.__setattr__("rounds", 0)


@pytest.mark.parametrize("entry_point", [cli.main, diagnostics.main, interactive.main])
def test_configuration_error_survives_closed_stderr(
    entry_point: Callable[[list[str] | None], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = io.StringIO()
    stream.close()
    monkeypatch.setattr(sys, "stderr", stream)
    assert entry_point(["--rounds", "0"]) == 2


def test_benchmark_error_survives_closed_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = io.StringIO()
    stream.close()

    def fail(settings: BenchmarkSettings, root: Path) -> NoReturn:
        raise BenchmarkError("telemetry failed")

    monkeypatch.setattr(cli, "run_benchmarks", fail)
    monkeypatch.setattr(sys, "stderr", stream)
    assert cli.main([]) == 1


def test_successful_benchmark_with_closed_stdout_is_operational_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = io.StringIO()
    stream.close()

    def run(settings: BenchmarkSettings, root: Path) -> None:
        settings.output.write_text("native pyperf result", encoding="utf-8")

    output = tmp_path / "report.json"
    monkeypatch.setattr(cli, "run_benchmarks", run)
    monkeypatch.setattr(sys, "stdout", stream)
    assert (
        cli.main(
            [
                "--rounds",
                "1",
                "--choices",
                "1",
                "--output",
                str(output),
            ]
        )
        == 1
    )
    assert output.read_text(encoding="utf-8") == "native pyperf result"


def test_runtime_benchmark_settings_failure_is_operational(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from pydantic_settings import SettingsError

    def fail(settings: BenchmarkSettings, root: Path) -> NoReturn:
        raise SettingsError("delegated benchmark configuration failed")

    monkeypatch.setattr(cli, "run_benchmarks", fail)
    assert cli.main([]) == 1
    assert capsys.readouterr().err.startswith("Benchmark error:")


def test_runtime_profile_settings_failure_is_operational(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from pydantic_settings import SettingsError

    def fail(settings: InteractiveSettings) -> NoReturn:
        raise SettingsError("delegated profile configuration failed")

    monkeypatch.setattr(interactive, "_profile", fail)
    assert interactive.main([]) == 1
    assert capsys.readouterr().err.startswith("Profile error:")
