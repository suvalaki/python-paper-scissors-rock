"""Validated workload settings without implicit performance thresholds."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkloadSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        env_prefix="MATRIX_BENCH_",
    )
    rounds: int = Field(default=10000, gt=0)
    choices: int = Field(default=3, gt=0)
    seed: int = Field(default=42, ge=0)
    sample_limit: int = Field(default=1024, gt=0)
    history_window: int = Field(default=32, ge=0)

    def workload(self) -> WorkloadSettings:
        return WorkloadSettings(
            rounds=self.rounds,
            choices=self.choices,
            seed=self.seed,
            sample_limit=self.sample_limit,
            history_window=self.history_window,
        )


class BenchmarkSettings(WorkloadSettings):
    """Unset tuning options retain pyperf's own defaults and calibration."""

    processes: int | None = Field(default=None, gt=0)
    values: int | None = Field(default=None, gt=0)
    loops: int | None = Field(default=None, ge=0)
    warmups: int | None = Field(default=None, ge=0)
    min_time: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    timeout: int | None = Field(default=None, gt=0)
    output: Path = Field(default_factory=lambda: Path("benchmarks/reports/pyperf.json"))

    @model_validator(mode="after")
    def supported_timeout(self) -> Self:
        if self.timeout is not None and sys.platform == "win32":
            raise ValueError(
                "pyperf --timeout is unsupported on Windows; omit --timeout"
            )
        return self


class DiagnosticSettings(WorkloadSettings):
    model_config = SettingsConfigDict(env_prefix="MATRIX_DIAG_")
    output: Path = Field(
        default_factory=lambda: Path("benchmarks/reports/diagnostics.json")
    )
    profile: Path | None = None

    @model_validator(mode="after")
    def separate_artifacts(self) -> Self:
        if self.profile is not None and self.profile.resolve() == self.output.resolve():
            raise ValueError("diagnostic output and profile must use different paths")
        return self


class InteractiveSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True, cli_kebab_case=True, cli_exit_on_error=False
    )
    rounds: int = Field(default=3, gt=0)
    seed: int = Field(default=42, ge=0)
    output: Path = Field(
        default_factory=lambda: Path("benchmarks/reports/interactive.json")
    )
