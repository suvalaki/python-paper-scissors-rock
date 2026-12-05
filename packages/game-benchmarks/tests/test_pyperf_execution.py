"""The public command delegates calibration and result files to native pyperf."""

import subprocess
import sys
from pathlib import Path
from typing import NoReturn

import pytest
from pydantic import ValidationError

from game_benchmarks import cli, execution
from game_benchmarks import settings as benchmark_settings
from game_benchmarks.errors import BenchmarkError, BenchmarkProcessError
from game_benchmarks.job import BenchmarkJob
from game_benchmarks.settings import BenchmarkSettings, WorkloadSettings


@pytest.fixture
def source_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(execution, "git_revision", lambda root: "revision")
    monkeypatch.setattr(execution, "source_fingerprint", lambda root: "source")


def test_execution_passes_a_compact_job_and_native_runner_flags(
    source_identity: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[list[str]] = []

    def run(command: list[str], *, check: bool) -> subprocess.CompletedProcess[bytes]:
        assert check
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    output = tmp_path / "nested" / "pyperf.json"
    with monkeypatch.context() as platform_patch:
        platform_patch.setattr(benchmark_settings.sys, "platform", "linux")
        settings = BenchmarkSettings(
            rounds=7,
            choices=4,
            seed=9,
            sample_limit=3,
            history_window=0,
            processes=2,
            values=3,
            loops=0,
            warmups=0,
            min_time=0.01,
            timeout=30,
            output=output,
        )
    monkeypatch.setattr(subprocess, "run", run)
    execution.run_benchmarks(settings, tmp_path)
    assert len(commands) == 1
    command = commands[0]
    assert command[:3] == [sys.executable, "-m", "game_benchmarks.worker"]
    job = BenchmarkJob.model_validate_json(command[3])
    assert job.workload == settings.workload()
    assert job.git_revision == "revision"
    assert job.source_sha256 == "source"
    assert "\n" not in command[3]
    assert command[4:] == [
        "--output",
        str(output.resolve()),
        "--processes",
        "2",
        "--values",
        "3",
        "--loops",
        "0",
        "--warmups",
        "0",
        "--min-time",
        "0.01",
        "--timeout",
        "30",
    ]
    assert output.parent.is_dir()
    assert not output.exists()


def test_execution_preserves_native_calibration_defaults(
    source_identity: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[list[str]] = []

    def run(command: list[str], *, check: bool) -> subprocess.CompletedProcess[bytes]:
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    output = tmp_path / "pyperf.json"
    monkeypatch.setattr(subprocess, "run", run)
    execution.run_benchmarks(BenchmarkSettings(output=output), tmp_path)
    assert len(commands) == 1
    assert commands[0][4:] == ["--output", str(output.resolve())]


def test_execution_refuses_existing_results_before_collecting_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "pyperf.json"
    output.write_text("previous native evidence", encoding="utf-8")

    def unexpected(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("existing evidence must be rejected before work starts")

    monkeypatch.setattr(execution, "git_revision", unexpected)
    monkeypatch.setattr(execution, "source_fingerprint", unexpected)
    monkeypatch.setattr(subprocess, "run", unexpected)
    with pytest.raises(BenchmarkError, match="output already exists"):
        execution.run_benchmarks(BenchmarkSettings(output=output), tmp_path)
    assert output.read_text(encoding="utf-8") == "previous native evidence"


def test_native_runner_failure_is_operational_and_keeps_native_partial_output(
    source_identity: None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "pyperf.json"

    def fail(command: list[str], *, check: bool) -> NoReturn:
        output.write_text("native partial result", encoding="utf-8")
        raise subprocess.CalledProcessError(7, command, stderr=b"worker failed\ninputs")

    monkeypatch.setattr(subprocess, "run", fail)
    assert cli.main(["--output", str(output)]) == 1
    error = capsys.readouterr().err
    assert error.startswith("Benchmark error: pyperf runner exited with status 7")
    assert "worker failed inputs" in error
    assert "Traceback" not in error
    assert "Configuration error:" not in error
    assert output.read_text(encoding="utf-8") == "native partial result"


def test_runner_launch_failure_is_operational(
    source_identity: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(command: list[str], *, check: bool) -> NoReturn:
        raise OSError("interpreter unavailable")

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(
        BenchmarkProcessError, match=r"pyperf could not start.*interpreter"
    ):
        execution.run_benchmarks(
            BenchmarkSettings(output=tmp_path / "pyperf.json"), tmp_path
        )


def test_cli_delegates_validated_settings_to_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[BenchmarkSettings, Path]] = []

    def run(settings: BenchmarkSettings, root: Path) -> None:
        calls.append((settings, root))

    output = tmp_path / "pyperf.json"
    monkeypatch.setattr(cli, "run_benchmarks", run)
    with monkeypatch.context() as platform_patch:
        platform_patch.setattr(benchmark_settings.sys, "platform", "linux")
        assert (
            cli.main(
                [
                    "--rounds",
                    "7",
                    "--choices",
                    "4",
                    "--seed",
                    "9",
                    "--sample-limit",
                    "3",
                    "--history-window",
                    "0",
                    "--processes",
                    "2",
                    "--values",
                    "3",
                    "--loops",
                    "0",
                    "--warmups",
                    "0",
                    "--min-time",
                    "0.01",
                    "--timeout",
                    "30",
                    "--output",
                    str(output),
                ]
            )
            == 0
        )
    assert len(calls) == 1
    settings, root = calls[0]
    assert root == Path.cwd()
    assert settings.workload() == WorkloadSettings(
        rounds=7, choices=4, seed=9, sample_limit=3, history_window=0
    )
    assert settings.processes == 2
    assert settings.values == 3
    assert settings.loops == settings.warmups == 0
    assert settings.min_time == 0.01
    assert settings.timeout == 30
    assert settings.output == output


def test_windows_rejects_native_timeout_before_backend_launch(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def unexpected(settings: BenchmarkSettings, root: Path) -> NoReturn:
        raise AssertionError("unsupported Windows timeout reached pyperf execution")

    monkeypatch.setattr(cli, "run_benchmarks", unexpected)
    with monkeypatch.context() as platform_patch:
        platform_patch.setattr(benchmark_settings.sys, "platform", "win32")
        with pytest.raises(ValidationError, match="unsupported on Windows"):
            BenchmarkSettings(timeout=20)
        assert cli.main(["--timeout", "20"]) == 2
    error = capsys.readouterr().err
    assert error.startswith("Configuration error:")
    assert "unsupported on Windows" in error


@pytest.mark.parametrize("platform", ["linux", "darwin"])
def test_non_windows_accepts_native_integer_timeout(
    platform: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with monkeypatch.context() as platform_patch:
        platform_patch.setattr(benchmark_settings.sys, "platform", platform)
        assert BenchmarkSettings(timeout=20).timeout == 20
        with pytest.raises(ValidationError, match="integer"):
            BenchmarkSettings.model_validate({"timeout": 0.5})


@pytest.mark.parametrize(
    "arguments",
    [
        ["--rounds", "0"],
        ["--repeats", "1"],
        ["--processes", "0"],
        ["--values", "0"],
        ["--loops", "-1"],
        ["--warmups", "-1"],
        ["--min-time", "nan"],
        ["--timeout", "inf"],
        ["--timeout", "0.5"],
    ],
)
def test_invalid_public_arguments_are_configuration_errors(
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def unexpected(settings: BenchmarkSettings, root: Path) -> NoReturn:
        raise AssertionError("invalid settings reached pyperf execution")

    monkeypatch.setattr(cli, "run_benchmarks", unexpected)
    assert cli.main(arguments) == 2
    assert capsys.readouterr().err.startswith("Configuration error:")


@pytest.mark.parametrize("failure", [TypeError("bad call"), ValueError("bad value")])
def test_public_command_preserves_programming_errors(
    failure: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(settings: BenchmarkSettings, root: Path) -> NoReturn:
        raise failure

    monkeypatch.setattr(cli, "run_benchmarks", fail)
    with pytest.raises(type(failure), match=str(failure)) as caught:
        cli.main([])
    assert caught.value is failure
