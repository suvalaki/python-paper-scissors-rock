"""Policy-owned command schemas compose shared typed training operations."""

from typing import override

from pydantic import Field, TypeAdapter
from pydantic_settings import CliSubCommand, SettingsConfigDict

from policy_training.benchmark_settings import BenchmarkSettings
from policy_training.settings.commands import (
    AdaptiveEvaluationCommand,
    DatasetAdaptiveEvaluationCommand,
    DatasetFrozenEvaluationCommand,
    DiagnosticCommand,
    FrozenEvaluationCommand,
    ResumeCommand,
    TrainCommand,
    TrainingSettings,
)
from policy_training.settings.experiments import (
    ExperimentSettings as GenericExperimentSettings,
)
from rps_q_learning_policy.training.experiments import (
    ExperimentSettings,
    RpsQLearningDatasetExperiment,
    RpsQLearningOpponentExperiment,
)

_CONFIG = TypeAdapter[ExperimentSettings](ExperimentSettings)


class RpsResumeCommand(ResumeCommand):
    @override
    def require_experiment(self, settings: GenericExperimentSettings) -> None:
        _CONFIG.validate_python(settings.model_dump(mode="python"))


class RpsTrainCommand(TrainCommand):
    experiment: ExperimentSettings = Field(
        default_factory=RpsQLearningOpponentExperiment
    )


class RpsFrozenEvaluationCommand(FrozenEvaluationCommand):
    experiment: RpsQLearningOpponentExperiment = Field(
        default_factory=RpsQLearningOpponentExperiment
    )


class RpsAdaptiveEvaluationCommand(AdaptiveEvaluationCommand):
    experiment: RpsQLearningOpponentExperiment = Field(
        default_factory=RpsQLearningOpponentExperiment
    )


class RpsDiagnosticCommand(DiagnosticCommand):
    experiment: ExperimentSettings = Field(
        default_factory=RpsQLearningOpponentExperiment
    )


class RpsDatasetFrozenEvaluationCommand(DatasetFrozenEvaluationCommand):
    experiment: RpsQLearningDatasetExperiment


class RpsDatasetAdaptiveEvaluationCommand(DatasetAdaptiveEvaluationCommand):
    experiment: RpsQLearningDatasetExperiment


class RpsTrainingSettings(TrainingSettings):
    model_config = SettingsConfigDict(cli_prog_name="rps-q-learning-train")
    train: CliSubCommand[RpsTrainCommand]
    resume: CliSubCommand[RpsResumeCommand]
    evaluate_frozen: CliSubCommand[RpsFrozenEvaluationCommand]
    evaluate_adaptive: CliSubCommand[RpsAdaptiveEvaluationCommand]
    diagnose: CliSubCommand[RpsDiagnosticCommand]
    evaluate_dataset_frozen: CliSubCommand[RpsDatasetFrozenEvaluationCommand]
    evaluate_dataset_adaptive: CliSubCommand[RpsDatasetAdaptiveEvaluationCommand]


class RpsBenchmarkSettings(BenchmarkSettings):
    experiment: ExperimentSettings = Field(
        default_factory=RpsQLearningOpponentExperiment
    )
