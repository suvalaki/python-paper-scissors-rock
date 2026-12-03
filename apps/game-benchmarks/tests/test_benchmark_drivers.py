"""Small correctness workloads exercise reports without noisy timing thresholds."""

import io
import sys
from pathlib import Path

import pytest

from game_benchmarks.cli import main
from game_benchmarks.interactive import InteractiveReport
from game_benchmarks.interactive import main as profile_play
from game_benchmarks.reporting import source_fingerprint
from game_benchmarks.schemas import BenchmarkReport
from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.suite import run_suite
from game_engine.measurement.samples import Operation


def test_small_suite_has_complete_metadata_and_equal_results() -> None:
    settings = BenchmarkSettings(
        rounds=5, choices=4, repeats=1, sample_limit=2, history_window=2
    )
    report = run_suite(settings, Path.cwd())
    assert report.schema_version == 1
    assert report.acceptance_budgets is None
    assert report.source_sha256 == source_fingerprint(Path.cwd())
    assert report.plain[0].completed_rounds == report.measured[0].completed_rounds == 5
    assert report.plain[0].first_score == report.measured[0].first_score
    operations = {row.operation: row for row in report.operations}
    assert operations[Operation.FEEDBACK].count == 14
    assert operations[Operation.HISTORY_READ].count == 6
    assert all(row.retained_samples <= 2 for row in report.operations)
    assert report.startup[0].phases.imports_wall_ns > 0
    assert [point.rounds for point in report.history_memory] == [0, 5]
    assert BenchmarkReport.model_validate_json(report.model_dump_json()) == report


def test_command_writes_report_and_profile(tmp_path: Path) -> None:
    output = tmp_path / "report.json"
    assert (
        main(
            [
                "--rounds",
                "3",
                "--choices",
                "1",
                "--repeats",
                "1",
                "--output",
                str(output),
            ]
        )
        == 0
    )
    report = BenchmarkReport.model_validate_json(output.read_text())
    assert report.choices == 1
    assert output.with_suffix(".profile.txt").is_file()
    assert main(["--rounds", "0"]) == 2


def test_interactive_timing_separates_waiting_and_completed_rounds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "interactive.json"
    monkeypatch.setattr(sys, "stdin", io.StringIO("paper\nq\n"))
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert profile_play(["--rounds", "3", "--output", str(output)]) == 0
    report = InteractiveReport.model_validate_json(output.read_text())
    assert report.completed_rounds == 1
    operations = {row.operation: row for row in report.operations}
    assert operations[Operation.HUMAN_WAIT].count == 2
    assert operations[Operation.POLICY_DECISION].count == 1
    assert operations[Operation.ROUND].count == 1
    assert profile_play(["--rounds", "0"]) == 2
