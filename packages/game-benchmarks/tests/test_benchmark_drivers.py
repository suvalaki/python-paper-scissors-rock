"""Small correctness workloads exercise reports without noisy timing thresholds."""

import io
import sys
from pathlib import Path

import pytest

from game_benchmarks.diagnostics import DiagnosticReport
from game_benchmarks.reporting import source_fingerprint
from game_benchmarks.settings import DiagnosticSettings
from game_engine.measurement.samples import Operation
from rock_paper_scissors.benchmarks.diagnostics import diagnose
from rock_paper_scissors.benchmarks.interactive import InteractiveReport
from rock_paper_scissors.benchmarks.interactive import main as profile_play


def test_small_diagnostic_has_complete_metadata_and_bounded_samples(
    tmp_path: Path,
) -> None:
    output = tmp_path / "diagnostics.json"
    settings = DiagnosticSettings(
        rounds=5, choices=4, sample_limit=2, history_window=2, output=output
    )
    diagnose(settings, Path.cwd())
    report = DiagnosticReport.model_validate_json(output.read_text(encoding="utf-8"))
    assert report.workload == settings.workload()
    assert report.git_revision
    assert report.source_sha256 == source_fingerprint(Path.cwd())
    operations = {row.operation: row for row in report.operations}
    assert operations[Operation.FEEDBACK].count == 14
    assert operations[Operation.HISTORY_READ].count == 2
    assert all(row.retained_samples <= 2 for row in report.operations)
    application = {row.operation: row for row in report.application_operations}
    assert application[Operation.ROUND].count == 5
    assert application[Operation.HUMAN_WAIT].count == 5
    assert all(row.retained_samples <= 2 for row in report.application_operations)
    assert [point.rounds for point in report.history_memory] == [0, 5]
    assert DiagnosticReport.model_validate_json(report.model_dump_json()) == report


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
