"""Select an explicit reader after bounded inspection; never execute benchmarks."""

from pathlib import Path

from game_benchmarks.reports.diagnostic import DiagnosticReader
from game_benchmarks.reports.input import read_document
from game_benchmarks.reports.native import NativePyperfReader
from game_benchmarks.reports.training import TrainingDiagnosticReader
from game_cli.reports.base import ReportReader
from game_cli.reports.models import ReportSummary


def report_reader(path: Path) -> ReportReader:
    raw = read_document(path).data
    if "benchmarks" in raw and "version" in raw:
        return NativePyperfReader()
    if raw.get("format") == "matrix-training-diagnostics-v1":
        return TrainingDiagnosticReader()
    if "workload" in raw and "history_memory" in raw:
        return DiagnosticReader()
    raise ValueError(
        "unsupported report; choose pyperf or a supported diagnostic report"
    )


def read_report(path: Path) -> ReportSummary:
    return report_reader(path).read(path)
