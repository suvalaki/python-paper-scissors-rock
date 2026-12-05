"""Each command declares its own inputs, outputs and behavior."""

from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, CliSubCommand, SettingsConfigDict

from dataset_support.series.partitions import HeldOutPartition
from policy_support.settings.counts import Count
from policy_training.settings.dataset import DatasetExperiment
from policy_training.settings.experiments import ExperimentSettings, OpponentExperiment
from policy_training.settings.neural_commands import (
    EvaluateNeuralCommand,
    TrainNeuralCommand,
)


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
    experiment: ExperimentSettings


class ResumeCommand(TrainingOutputs):
    source: Path

    def require_experiment(self, settings: ExperimentSettings) -> None:
        """Generic resume accepts either learner; policy owners may specialize."""
        pass


class EvaluationFiles(Command):
    table: Path
    report: Path
    seeds: tuple[Count, ...] = (101, 102, 103)

    @model_validator(mode="after")
    def distinct_paths(self) -> Self:
        if self.table.resolve() == self.report.resolve():
            raise ValueError("evaluation must not replace its inference input")
        return self


class EvaluationCommand(EvaluationFiles):
    experiment: OpponentExperiment


class FrozenEvaluationCommand(EvaluationCommand):
    """Evaluate without changing table values or exploration state."""


class AdaptiveEvaluationCommand(EvaluationCommand):
    """Start each held-out session from the same table, then allow updates."""


class DatasetEvaluationCommand(EvaluationFiles):
    experiment: DatasetExperiment
    partition: HeldOutPartition


class DatasetFrozenEvaluationCommand(DatasetEvaluationCommand):
    """Evaluate the selected held-out range without parameter updates."""


class DatasetAdaptiveEvaluationCommand(DatasetEvaluationCommand):
    """Start each held-out segment from the source artifact, then adapt locally."""


class DiagnosticCommand(Command):
    experiment: ExperimentSettings
    segments: Count = Field(default=2, ge=1)
    sample_limit: Count = Field(default=1024, ge=1)
    report: Path


class TrainingSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        cli_kebab_case=True,
        # Validate required fields after JSON objects and dotted options are merged.
        cli_enforce_required=False,
        cli_exit_on_error=False,
        cli_prog_name="policy-train",
    )
    train: CliSubCommand[TrainCommand]
    resume: CliSubCommand[ResumeCommand]
    evaluate_frozen: CliSubCommand[FrozenEvaluationCommand]
    evaluate_adaptive: CliSubCommand[AdaptiveEvaluationCommand]
    evaluate_dataset_frozen: CliSubCommand[DatasetFrozenEvaluationCommand]
    evaluate_dataset_adaptive: CliSubCommand[DatasetAdaptiveEvaluationCommand]
    diagnose: CliSubCommand[DiagnosticCommand]


class AllTrainingSettings(TrainingSettings):
    """The shared trainer also dispatches installed neural policies."""

    train_neural: CliSubCommand[TrainNeuralCommand]
    evaluate_neural: CliSubCommand[EvaluateNeuralCommand]
