"""Validate existing callback/memory snapshots without running workloads."""

from pathlib import Path
from typing import override

from pydantic import BaseModel, ConfigDict, Field

from game_benchmarks.reports.input import read_document
from game_benchmarks.schemas import MemoryPoint, NonnegativeInt, OperationReport
from game_cli.reports.base import ReportReader
from game_cli.reports.models import ReportFamily, ReportSection, ReportSummary


class WorkloadSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rounds: NonnegativeInt = Field(ge=1)
    choices: NonnegativeInt = Field(ge=1)
    seed: NonnegativeInt
    sample_limit: NonnegativeInt = Field(ge=1)
    history_window: NonnegativeInt


class RecordedOperation(OperationReport):
    model_config = ConfigDict(extra="forbid")


class RecordedMemory(MemoryPoint):
    model_config = ConfigDict(extra="forbid")


class DiagnosticSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workload: WorkloadSnapshot
    git_revision: str
    source_sha256: str
    operations: tuple[RecordedOperation, ...]
    application_operations: tuple[RecordedOperation, ...]
    history_memory: tuple[RecordedMemory, ...]


def operation_section(operation: OperationReport) -> ReportSection:
    return ReportSection(
        operation.operation.value,
        (
            ("count", str(operation.count)),
            ("retained samples", str(operation.retained_samples)),
            ("total wall ns", str(operation.total_wall_ns)),
            ("total CPU ns", str(operation.total_cpu_ns)),
            ("recent median ns", str(operation.median_recent_ns)),
            ("recent p99 ns", str(operation.p99_recent_ns)),
            ("minimum ns", str(operation.min_ns)),
            ("maximum ns", str(operation.max_ns)),
        ),
    )


class DiagnosticReader(ReportReader):
    @override
    def read(self, path: Path, /) -> ReportSummary:
        report = DiagnosticSnapshot.model_validate(read_document(path).data)
        provenance = ReportSection(
            "Workload and provenance",
            (
                ("revision", report.git_revision),
                ("source SHA256", report.source_sha256),
                ("rounds", str(report.workload.rounds)),
                ("choices", str(report.workload.choices)),
                ("seed", str(report.workload.seed)),
                ("sample limit", str(report.workload.sample_limit)),
                ("history window", str(report.workload.history_window)),
            ),
        )
        operations = tuple(
            operation_section(item)
            for item in (*report.operations, *report.application_operations)
        )
        memory = tuple(
            ReportSection(
                f"Python history memory at {item.rounds} rounds",
                (
                    ("retained bytes", str(item.retained_python_bytes)),
                    ("peak bytes", str(item.peak_python_bytes)),
                ),
            )
            for item in report.history_memory
        )
        return ReportSummary(
            path, ReportFamily.CALLBACK_DIAGNOSTICS, (provenance, *operations, *memory)
        )
