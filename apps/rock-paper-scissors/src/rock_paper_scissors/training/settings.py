"""Concrete command schemas supply the standard game without hidden library presets."""

from pydantic import Field
from pydantic_settings import CliSubCommand, SettingsConfigDict

from policy_training.benchmark_settings import (
    BenchmarkSettings as MatrixBenchmarkSettings,
)
from policy_training.settings.commands import (
    AdaptiveEvaluationCommand,
    DiagnosticCommand,
    FrozenEvaluationCommand,
    TrainCommand,
    TrainingSettings,
)
from rock_paper_scissors.training.experiments import ExperimentSettings
from rock_paper_scissors.training.opponents import RpsOpponentExperiment


class RpsTrainCommand(TrainCommand):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)


class RpsFrozenEvaluationCommand(FrozenEvaluationCommand):
    experiment: RpsOpponentExperiment = Field(default_factory=RpsOpponentExperiment)


class RpsAdaptiveEvaluationCommand(AdaptiveEvaluationCommand):
    experiment: RpsOpponentExperiment = Field(default_factory=RpsOpponentExperiment)


class RpsDiagnosticCommand(DiagnosticCommand):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)


class RpsTrainingSettings(TrainingSettings):
    model_config = SettingsConfigDict(cli_prog_name="rock-paper-scissors-train")
    train: CliSubCommand[RpsTrainCommand]
    evaluate_frozen: CliSubCommand[RpsFrozenEvaluationCommand]
    evaluate_adaptive: CliSubCommand[RpsAdaptiveEvaluationCommand]
    diagnose: CliSubCommand[RpsDiagnosticCommand]


class RpsBenchmarkSettings(MatrixBenchmarkSettings):
    experiment: ExperimentSettings = Field(default_factory=RpsOpponentExperiment)
