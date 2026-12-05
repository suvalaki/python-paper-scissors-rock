"""Pydantic Settings owns command parsing and typed command dispatch."""

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError, get_subcommand

from game_cli.terminal import run_terminal, write_diagnostic
from policy_training.application import evaluate_file, resume, train
from policy_training.diagnostics import diagnose
from policy_training.evaluation import AdaptiveEvaluation, FrozenEvaluation
from policy_training.series.application import evaluate_dataset_file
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


def _run(
    args: list[str] | None, settings_type: type[TrainingSettings] = TrainingSettings
) -> int:
    try:
        settings = CliApp.run(settings_type, cli_args=args, cli_exit_on_error=False)
        command = get_subcommand(settings, is_required=True)
    except (SettingsError, ValidationError) as error:
        write_diagnostic(f"Configuration error: {error}")
        return 2
    try:
        _execute(command)
    except (OSError, UnicodeError, ValueError, RuntimeError) as error:
        write_diagnostic(f"Training error: {error}")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


def _execute(command: object) -> None:
    if isinstance(command, TrainCommand):
        train(command)
    elif isinstance(command, ResumeCommand):
        resume(command)
    elif isinstance(command, FrozenEvaluationCommand):
        evaluate_file(command, FrozenEvaluation())
    elif isinstance(command, AdaptiveEvaluationCommand):
        evaluate_file(command, AdaptiveEvaluation())
    elif isinstance(command, DatasetFrozenEvaluationCommand):
        evaluate_dataset_file(command, FrozenEvaluation())
    elif isinstance(command, DatasetAdaptiveEvaluationCommand):
        evaluate_dataset_file(command, AdaptiveEvaluation())
    elif isinstance(command, DiagnosticCommand):
        diagnose(command)
    else:
        raise SettingsError("select a training command")


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))


def run_with_settings(
    args: list[str] | None, settings_type: type[TrainingSettings]
) -> int:
    return run_terminal(lambda: _run(args, settings_type))
