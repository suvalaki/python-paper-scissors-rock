"""Diagnostic snapshots describe callback attribution and Python memory retention."""

from typing import Annotated

from pydantic import BaseModel, Field

from game_engine.measurement.samples import Operation

NonnegativeInt = Annotated[int, Field(ge=0, strict=True)]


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


class MemoryPoint(BaseModel):
    rounds: NonnegativeInt
    retained_python_bytes: NonnegativeInt
    peak_python_bytes: NonnegativeInt
