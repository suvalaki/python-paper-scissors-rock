"""Validated workload settings without implicit performance thresholds."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BenchmarkSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        env_prefix="MATRIX_BENCH_",
    )
    rounds: int = Field(default=10000, gt=0)
    choices: int = Field(default=3, gt=0)
    repeats: int = Field(default=5, gt=0)
    seed: int = Field(default=42, ge=0)
    sample_limit: int = Field(default=1024, gt=0)
    history_window: int = Field(default=32, ge=0)
    output: Path = Field(
        default_factory=lambda: Path("benchmarks/reports/phase1-baseline.json")
    )


class InteractiveSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True, cli_kebab_case=True, cli_exit_on_error=False
    )
    rounds: int = Field(default=3, gt=0)
    seed: int = Field(default=42, ge=0)
    output: Path = Field(
        default_factory=lambda: Path("benchmarks/reports/interactive.json")
    )
