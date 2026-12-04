"""Compatibility command schemas retain the earlier mixed-learner RPS interface."""

from pydantic import Field
from pydantic_settings import CliSubCommand, SettingsConfigDict

from policy_training.benchmark_settings import BenchmarkSettings
from policy_training.settings.commands import (
    AdaptiveEvaluationCommand,
    DatasetAdaptiveEvaluationCommand,
    DatasetFrozenEvaluationCommand,
    DiagnosticCommand,
    FrozenEvaluationCommand,
    TrainCommand,
    TrainingSettings,
)
from rps_policy_support.training.dataset import RpsDatasetExperiment
from rps_policy_support.training.experiments import ExperimentSettings
from rps_policy_support.training.opponents import RpsOpponentExperiment


class RpsTrainCommand(TrainCommand):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)


class RpsFrozenEvaluationCommand(FrozenEvaluationCommand):
    experiment: RpsOpponentExperiment = Field(default_factory=RpsOpponentExperiment)


class RpsAdaptiveEvaluationCommand(AdaptiveEvaluationCommand):
    experiment: RpsOpponentExperiment = Field(default_factory=RpsOpponentExperiment)


class RpsDiagnosticCommand(DiagnosticCommand):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)


class RpsDatasetFrozenEvaluationCommand(DatasetFrozenEvaluationCommand):
    experiment: RpsDatasetExperiment


class RpsDatasetAdaptiveEvaluationCommand(DatasetAdaptiveEvaluationCommand):
    experiment: RpsDatasetExperiment


class RpsTrainingSettings(TrainingSettings):
    model_config = SettingsConfigDict(cli_prog_name="rock-paper-scissors-train")
    train: CliSubCommand[RpsTrainCommand]
    evaluate_frozen: CliSubCommand[RpsFrozenEvaluationCommand]
    evaluate_adaptive: CliSubCommand[RpsAdaptiveEvaluationCommand]
    diagnose: CliSubCommand[RpsDiagnosticCommand]
    evaluate_dataset_frozen: CliSubCommand[RpsDatasetFrozenEvaluationCommand]
    evaluate_dataset_adaptive: CliSubCommand[RpsDatasetAdaptiveEvaluationCommand]


class RpsBenchmarkSettings(BenchmarkSettings):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)
