"""Each command declares its own inputs, outputs and behavior."""

from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, CliSubCommand, SettingsConfigDict

from policy_support.settings.counts import Count
from policy_training.settings.experiments import ExperimentSettings, OpponentExperiment


class Command(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid", frozen=True)


class TrainingOutputs(Command):
    table: Path
    checkpoint: Path
    report: Path
    segments: Count = Field(default=10, ge=1)

    @model_validator(mode="after")
    def distinct_outputs(self) -> Self:
        paths = tuple(
            path.resolve() for path in (self.table, self.checkpoint, self.report)
        )
        if len(set(paths)) != len(paths):
            raise ValueError("table, checkpoint and report need distinct paths")
        return self


class TrainCommand(TrainingOutputs):
    experiment: ExperimentSettings = Field(default_factory=OpponentExperiment)


class ResumeCommand(TrainingOutputs):
    source: Path


class EvaluationCommand(Command):
    table: Path
    report: Path
    experiment: OpponentExperiment = Field(default_factory=OpponentExperiment)
    seeds: tuple[Count, ...] = (101, 102, 103)

    @model_validator(mode="after")
    def distinct_paths(self) -> Self:
        if self.table.resolve() == self.report.resolve():
            raise ValueError("evaluation must not replace its inference input")
        return self


class FrozenEvaluationCommand(EvaluationCommand):
    """Evaluate without changing table values or exploration state."""


class AdaptiveEvaluationCommand(EvaluationCommand):
    """Start each held-out session from the same table, then allow updates."""


class DiagnosticCommand(Command):
    experiment: ExperimentSettings = Field(default_factory=OpponentExperiment)
    segments: Count = Field(default=2, ge=1)
    sample_limit: Count = Field(default=1024, ge=1)
    report: Path


class TrainingSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        cli_prog_name="matrix-train",
    )
    train: CliSubCommand[TrainCommand]
    resume: CliSubCommand[ResumeCommand]
    evaluate_frozen: CliSubCommand[FrozenEvaluationCommand]
    evaluate_adaptive: CliSubCommand[AdaptiveEvaluationCommand]
    diagnose: CliSubCommand[DiagnosticCommand]
