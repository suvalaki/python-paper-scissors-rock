"""Pydantic Settings owns command parsing and typed command dispatch."""

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError, get_subcommand

from game_cli.terminal import run_terminal, write_diagnostic
from policy_training.settings.commands import (
    AdaptiveEvaluationCommand,
    AllTrainingSettings,
    DatasetAdaptiveEvaluationCommand,
    DatasetFrozenEvaluationCommand,
    DiagnosticCommand,
    FrozenEvaluationCommand,
    ResumeCommand,
    TrainCommand,
    TrainingSettings,
)
from policy_training.settings.neural_commands import NeuralCommand


def _run(
    args: list[str] | None, settings_type: type[TrainingSettings] = AllTrainingSettings
) -> int:
    try:
        settings = CliApp.run(settings_type, cli_args=args, cli_exit_on_error=False)
        command = get_subcommand(settings, is_required=True)
    except (SettingsError, ValidationError) as error:
        write_diagnostic(f"Configuration error: {error}")
        return 2
    try:
        _execute(command)
    except ModuleNotFoundError as error:
        write_diagnostic(
            f"Missing module {error.name!r}. Install policy-training[tabular] for "
            "table learning, or policy-training[neural] and the selected neural "
            "instance's training extra."
        )
        return 1
    except (OSError, UnicodeError, ValueError, RuntimeError) as error:
        write_diagnostic(f"Training error: {error}")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


def _execute(command: object) -> None:
    if isinstance(command, NeuralCommand):
        try:
            command.execute()
        except ModuleNotFoundError as error:
            raise RuntimeError(
                f"Missing module {error.name!r}. Install policy-training[neural] "
                "and the selected policy instance's training extra."
            ) from error
    elif isinstance(command, TrainCommand):
        from policy_training.application import train

        train(command)
    elif isinstance(command, ResumeCommand):
        from policy_training.application import resume

        resume(command)
    elif isinstance(command, FrozenEvaluationCommand):
        from policy_training.application import evaluate_file
        from policy_training.evaluation import FrozenEvaluation

        evaluate_file(command, FrozenEvaluation())
    elif isinstance(command, AdaptiveEvaluationCommand):
        from policy_training.application import evaluate_file
        from policy_training.evaluation import AdaptiveEvaluation

        evaluate_file(command, AdaptiveEvaluation())
    elif isinstance(command, DatasetFrozenEvaluationCommand):
        from policy_training.evaluation import FrozenEvaluation
        from policy_training.series.application import evaluate_dataset_file

        evaluate_dataset_file(command, FrozenEvaluation())
    elif isinstance(command, DatasetAdaptiveEvaluationCommand):
        from policy_training.evaluation import AdaptiveEvaluation
        from policy_training.series.application import evaluate_dataset_file

        evaluate_dataset_file(command, AdaptiveEvaluation())
    elif isinstance(command, DiagnosticCommand):
        from policy_training.diagnostics import diagnose

        diagnose(command)
    else:
        raise SettingsError("select a training command")


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))


def run_with_settings(
    args: list[str] | None, settings_type: type[TrainingSettings]
) -> int:
    return run_terminal(lambda: _run(args, settings_type))
