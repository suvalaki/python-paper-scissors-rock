"""Training diagnostic data can be inspected without importing a trainer."""

import json
from pathlib import Path
from typing import Literal, override

from pydantic import BaseModel, ConfigDict, Field

from game_benchmarks.reports.diagnostic import RecordedOperation, operation_section
from game_benchmarks.reports.input import read_document
from game_benchmarks.schemas import NonnegativeInt
from game_cli.reports.base import ReportReader
from game_cli.reports.models import ReportFamily, ReportSection, ReportSummary


class DenseStorage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    player: Literal["FIRST", "SECOND"]
    q_bytes: NonnegativeInt
    visit_bytes: NonnegativeInt
    rng_bytes: NonnegativeInt


class PythonMemory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retained_python_bytes: NonnegativeInt
    peak_python_bytes: NonnegativeInt


class ProducerVersions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skrl: str = Field(min_length=1)
    torch: str = Field(min_length=1)
    backend: str = Field(min_length=1)
    support: str = Field(min_length=1)


class TrainingSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: Literal["matrix-training-diagnostics-v1"]
    configuration: dict[str, object]
    versions: ProducerVersions
    operations: tuple[RecordedOperation, ...]
    dense_storage: tuple[DenseStorage, ...]
    python_memory: PythonMemory
    memory_scope: str


class TrainingDiagnosticReader(ReportReader):
    @override
    def read(self, path: Path, /) -> ReportSummary:
        report = TrainingSnapshot.model_validate(read_document(path).data)
        provenance = ReportSection(
            "Training configuration and versions",
            (
                ("configuration", json.dumps(report.configuration, sort_keys=True)),
                ("skrl", report.versions.skrl),
                ("torch", report.versions.torch),
                ("backend", report.versions.backend),
                ("support", report.versions.support),
            ),
        )
        operations = tuple(operation_section(item) for item in report.operations)
        storage = tuple(
            ReportSection(
                f"Dense storage: {item.player}",
                (
                    ("Q bytes", str(item.q_bytes)),
                    ("visit bytes", str(item.visit_bytes)),
                    ("RNG bytes", str(item.rng_bytes)),
                ),
            )
            for item in report.dense_storage
        )
        memory = ReportSection(
            "Python memory",
            (
                ("retained bytes", str(report.python_memory.retained_python_bytes)),
                ("peak bytes", str(report.python_memory.peak_python_bytes)),
                ("scope", report.memory_scope),
            ),
        )
        return ReportSummary(
            path,
            ReportFamily.TRAINING_DIAGNOSTICS,
            (provenance, *operations, *storage, memory),
        )
