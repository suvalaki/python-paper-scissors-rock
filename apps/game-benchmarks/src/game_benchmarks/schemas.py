"""Typed versioned benchmark reports and validated subprocess measurements."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from game_engine.measurement.samples import Operation

NonnegativeInt = Annotated[int, Field(ge=0, strict=True)]
PositiveInt = Annotated[int, Field(gt=0, strict=True)]
FiniteScore = Annotated[float, Field(allow_inf_nan=False, strict=True)]


class OperationReport(BaseModel):
    operation: Operation
    count: NonnegativeInt
    retained_samples: NonnegativeInt
    total_wall_ns: NonnegativeInt
    total_cpu_ns: NonnegativeInt
    median_recent_ns: NonnegativeInt
    p99_recent_ns: NonnegativeInt
    min_ns: NonnegativeInt
    max_ns: NonnegativeInt


class SessionSample(BaseModel):
    wall_ns: NonnegativeInt
    cpu_ns: NonnegativeInt
    completed_rounds: NonnegativeInt
    first_score: FiniteScore
    second_score: FiniteScore


class StartupPhases(BaseModel):
    model_config = ConfigDict(extra="forbid")
    imports_wall_ns: NonnegativeInt
    configuration_wall_ns: NonnegativeInt
    assembly_wall_ns: NonnegativeInt
    total_cpu_ns: NonnegativeInt


class StartupSample(BaseModel):
    process_wall_ns: NonnegativeInt
    phases: StartupPhases


class MemoryPoint(BaseModel):
    rounds: NonnegativeInt
    retained_python_bytes: NonnegativeInt
    peak_python_bytes: NonnegativeInt


class VersionInfo(BaseModel):
    package: str
    version: str


class ProfileArtifact(BaseModel):
    """Immutable profile paired with the JSON, relative to its parent directory."""

    path: str
    sha256: str


class BenchmarkReport(BaseModel):
    schema_version: Literal[1] = 1
    git_revision: str
    source_sha256: str
    python: str
    platform: str
    machine: str
    logical_cpus: PositiveInt | None
    versions: list[VersionInfo]
    rounds: PositiveInt
    choices: PositiveInt
    repeats: PositiveInt
    seed: NonnegativeInt
    sample_limit: PositiveInt
    history_window: NonnegativeInt
    warmup: str
    storage: str
    rendering: str
    matrix: str
    acceptance_budgets: None = None
    plain: list[SessionSample]
    measured: list[SessionSample]
    instrumentation_wall_ratio: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    operations: list[OperationReport]
    application_rounds: NonnegativeInt
    application_operations: list[OperationReport]
    startup: list[StartupSample]
    history_memory: list[MemoryPoint]
    limitations: list[str]
    profile_artifact: ProfileArtifact | None = None
