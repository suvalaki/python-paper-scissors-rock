"""Each reader preserves report families and delegates native timing statistics."""

import json
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

import pyperf
import pytest

from game_benchmarks.reports.diagnostic import DiagnosticReader
from game_benchmarks.reports.loader import read_report
from game_benchmarks.reports.native import NativePyperfReader
from game_benchmarks.reports.training import TrainingDiagnosticReader
from game_cli.reports.models import ReportFamily
from game_cli.reports.plain import PlainReportView


def test_native_file_uses_pyperf_statistics_without_modifying_source(
    native_report: Path,
) -> None:
    before = native_report.read_bytes()
    report = read_report(native_report)
    assert report.family is ReportFamily.PYPERF
    fields = dict(report.sections[0].fields)
    assert fields["samples"] == "3"
    assert fields["unit"] == "second"
    assert float(fields["mean"]) == pytest.approx(0.2)
    assert float(fields["median"]) == pytest.approx(0.2)
    assert float(fields["standard deviation"]) == pytest.approx(0.1)
    assert fields["source_sha256"] == "f" * 64
    assert native_report.read_bytes() == before
    assert "Pyperf report:" in PlainReportView().present(report)


def test_warmup_only_native_file_is_not_presented_as_a_measured_distribution(
    tmp_path: Path,
) -> None:
    run = pyperf.Run(
        (),
        warmups=((1, 0.1),),
        metadata={"name": "warmup", "unit": "second"},
        collect_metadata=False,
    )
    suite = pyperf.BenchmarkSuite((pyperf.Benchmark((run,)),))
    path = tmp_path / "warmup.json"
    suite.dump(str(path))
    fields = dict(read_report(path).sections[0].fields)
    assert fields["samples"] == "0"
    assert "mean" not in fields
    assert "No measured values" in fields["measurement"]


def test_actual_diagnostic_model_preserves_operations_memory_and_recorded_settings(
    diagnostic_report: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MATRIX_BENCH_ROUNDS", "999999")
    report = read_report(diagnostic_report)
    assert report.family is ReportFamily.CALLBACK_DIAGNOSTICS
    assert dict(report.sections[0].fields)["rounds"] == "4"
    assert report.sections[1].title == "policy_decision"
    assert dict(report.sections[1].fields)["count"] == "4"
    assert dict(report.sections[2].fields)["retained bytes"] == "1024"


def test_training_diagnostic_does_not_become_a_timing_distribution(
    training_diagnostic_report: Path,
) -> None:
    report = read_report(training_diagnostic_report)
    assert report.family is ReportFamily.TRAINING_DIAGNOSTICS
    assert dict(report.sections[0].fields)["torch"] == "2"
    assert report.sections[1].title == "learner_update"
    assert dict(report.sections[2].fields)["Q bytes"] == "132"
    assert "scope" in dict(report.sections[-1].fields)


def test_viewer_never_launches_a_benchmark_process(
    native_report: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("report reading launched a process")

    monkeypatch.setattr(subprocess, "Popen", unexpected)
    assert read_report(native_report).family is ReportFamily.PYPERF


@pytest.mark.parametrize(
    "fixture", ["native_report", "diagnostic_report", "training_diagnostic_report"]
)
def test_cold_viewer_imports_no_training_tensor_or_widget_modules(
    fixture: str, request: pytest.FixtureRequest
) -> None:
    path = request.getfixturevalue(fixture)
    code = """
import importlib.abc
import sys
class Blocked(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch', 'skrl', 'skrl_policy_support', 'policy_training', 'textual'}:
            raise AssertionError('unexpected optional import: ' + fullname)
sys.meta_path.insert(0, Blocked())
from game_benchmarks.reports.loader import read_report
read_report(__import__('pathlib').Path(sys.argv[1]))
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "reader", [NativePyperfReader(), DiagnosticReader(), TrainingDiagnosticReader()]
)
def test_direct_readers_have_the_same_file_size_boundary(
    reader: NativePyperfReader | DiagnosticReader | TrainingDiagnosticReader,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from game_benchmarks.reports import input as report_input

    monkeypatch.setattr(report_input, "MAX_REPORT_BYTES", 16)
    path = tmp_path / "oversized.json"
    path.write_text(json.dumps({"workload": "x" * 30}))
    with pytest.raises(ValueError, match="size limit"):
        reader.read(path)
