"""Publishing report evidence never exposes a newly generated incomplete bundle."""

from pathlib import Path
from typing import NoReturn

import pytest

from game_benchmarks import cli
from game_benchmarks.schemas import BenchmarkReport
from game_benchmarks.settings import BenchmarkSettings


@pytest.fixture
def report() -> BenchmarkReport:
    return BenchmarkReport(
        git_revision="revision",
        source_sha256="digest",
        python="python",
        platform="os",
        machine="machine",
        logical_cpus=1,
        versions=[],
        rounds=1,
        choices=1,
        repeats=1,
        seed=0,
        sample_limit=1,
        history_window=0,
        warmup="excluded",
        storage="memory",
        rendering="none",
        matrix="standard",
        plain=[],
        measured=[],
        instrumentation_wall_ratio=1.0,
        operations=[],
        application_rounds=1,
        application_operations=[],
        startup=[],
        history_memory=[],
        limitations=[],
    )


def prepare_output(tmp_path: Path) -> Path:
    output = tmp_path / "report.json"
    output.write_text("previous report", encoding="utf-8")
    output.with_suffix(".profile.txt").write_text("previous profile", encoding="utf-8")
    return output


def test_profile_generation_failure_preserves_previous_bundle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, report: BenchmarkReport
) -> None:
    output = prepare_output(tmp_path)

    def fail(settings: BenchmarkSettings) -> NoReturn:
        raise RuntimeError("profiling failed")

    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", fail)
    assert cli.main(["--output", str(output)]) == 1
    assert output.read_text() == "previous report"
    assert output.with_suffix(".profile.txt").read_text() == "previous profile"


def test_profile_write_failure_preserves_previous_bundle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, report: BenchmarkReport
) -> None:
    output = prepare_output(tmp_path)
    original = Path.write_text

    def fail_profile(path: Path, data: str, *args: object, **kwargs: object) -> int:
        if path.suffix == ".txt":
            raise OSError("profile disk failure")
        return original(path, data, encoding="utf-8")

    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", lambda settings: "new profile")
    monkeypatch.setattr(Path, "write_text", fail_profile)
    assert cli.main(["--output", str(output)]) == 1
    assert output.read_text() == "previous report"
    assert output.with_suffix(".profile.txt").read_text() == "previous profile"


def test_report_staging_failure_preserves_previous_bundle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, report: BenchmarkReport
) -> None:
    output = prepare_output(tmp_path)
    original = Path.write_text

    def fail_report(path: Path, data: str, *args: object, **kwargs: object) -> int:
        if path.suffix == ".json":
            raise OSError("report disk failure")
        return original(path, data, encoding="utf-8", newline="\n")

    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", lambda settings: "new profile")
    monkeypatch.setattr(Path, "write_text", fail_report)
    assert cli.main(["--output", str(output)]) == 1
    assert output.read_text() == "previous report"
    assert output.with_suffix(".profile.txt").read_text() == "previous profile"


@pytest.mark.parametrize("destination", ["report.json", "report.profile.txt"])
def test_publication_failure_preserves_previous_bundle(
    destination: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    report: BenchmarkReport,
) -> None:
    output = prepare_output(tmp_path)
    original = Path.replace

    def fail_publish(path: Path, target: str | Path) -> Path:
        if Path(target) == tmp_path / destination and path.name != "previous-profile":
            raise OSError("publication failed")
        return original(path, target)

    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", lambda settings: "new profile")
    monkeypatch.setattr(Path, "replace", fail_publish)
    assert cli.main(["--output", str(output)]) == 1
    assert output.read_text() == "previous report"
    assert output.with_suffix(".profile.txt").read_text() == "previous profile"


def test_failed_first_publication_leaves_no_visible_pair(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    report: BenchmarkReport,
) -> None:
    output = tmp_path / "report.json"
    original = Path.replace

    def fail_publish(path: Path, target: str | Path) -> Path:
        if Path(target) == output:
            raise OSError("publication failed")
        return original(path, target)

    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", lambda settings: "new profile")
    monkeypatch.setattr(Path, "replace", fail_publish)
    assert cli.main(["--output", str(output)]) == 1
    assert not output.exists()
    assert not output.with_suffix(".profile.txt").exists()


def test_report_preserves_immutable_matching_profiles(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    report: BenchmarkReport,
) -> None:
    from hashlib import sha256

    output = tmp_path / "report.json"
    monkeypatch.setattr(cli, "run_suite", lambda settings, root: report)
    monkeypatch.setattr(cli, "profile_workload", lambda settings: "first profile\n")
    assert cli.main(["--output", str(output)]) == 0
    first = BenchmarkReport.model_validate_json(output.read_text())
    assert first.profile_artifact is not None
    first_path = tmp_path / first.profile_artifact.path
    first_bytes = first_path.read_bytes()
    assert first_bytes == b"first profile\n"
    assert first.profile_artifact.sha256 == sha256(first_bytes).hexdigest()

    monkeypatch.setattr(cli, "profile_workload", lambda settings: "second profile\n")
    assert cli.main(["--output", str(output)]) == 0
    second = BenchmarkReport.model_validate_json(output.read_text())
    assert second.profile_artifact is not None
    assert second.profile_artifact.path != first.profile_artifact.path
    assert first_path.read_bytes() == first_bytes
    second_bytes = (tmp_path / second.profile_artifact.path).read_bytes()
    assert second.profile_artifact.sha256 == sha256(second_bytes).hexdigest()
    assert second_bytes == b"second profile\n"
    assert output.with_suffix(".profile.txt").read_bytes() == second_bytes
