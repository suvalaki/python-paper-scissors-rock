"""Typed versioned benchmark reports and validated subprocess measurements."""

from typing import Literal

from pydantic import BaseModel

from game_engine.measurement.samples import Operation


class OperationReport(BaseModel):
    operation: Operation
    count: int
    retained_samples: int
    total_wall_ns: int
    total_cpu_ns: int
    median_recent_ns: int
    p99_recent_ns: int
    min_ns: int
    max_ns: int


class SessionSample(BaseModel):
    wall_ns: int
    cpu_ns: int
    completed_rounds: int
    first_score: float
    second_score: float


class StartupPhases(BaseModel):
    imports_wall_ns: int
    configuration_wall_ns: int
    assembly_wall_ns: int
    total_cpu_ns: int


class StartupSample(BaseModel):
    process_wall_ns: int
    phases: StartupPhases


class MemoryPoint(BaseModel):
    rounds: int
    retained_python_bytes: int
    peak_python_bytes: int


class VersionInfo(BaseModel):
    package: str
    version: str


class BenchmarkReport(BaseModel):
    schema_version: Literal[1] = 1
    git_revision: str
    source_sha256: str
    python: str
    platform: str
    machine: str
    logical_cpus: int | None
    versions: list[VersionInfo]
    rounds: int
    choices: int
    repeats: int
    seed: int
    sample_limit: int
    history_window: int
    warmup: str
    storage: str
    rendering: str
    matrix: str
    acceptance_budgets: None = None
    plain: list[SessionSample]
    measured: list[SessionSample]
    instrumentation_wall_ratio: float
    operations: list[OperationReport]
    application_rounds: int
    application_operations: list[OperationReport]
    startup: list[StartupSample]
    history_memory: list[MemoryPoint]
    limitations: list[str]
