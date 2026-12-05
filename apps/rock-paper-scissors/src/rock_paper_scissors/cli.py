"""Pydantic Settings owns parsing; the entry point maps results to exit codes."""

import sys

from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.cli import exit_code
from game_cli.experience.information import PlainMatchInformationView
from game_cli.experience.json_results import JsonResultsPresentation
from game_cli.experience.results_terminal import ResultsPresentation
from game_cli.experience.state import MatchState
from game_cli.experience.terminal import (
    ExperiencePresentation,
    ExperiencePresentationFactory,
)
from game_cli.sessions.control import PlaybackControl
from game_cli.terminal import run_terminal, write_diagnostic
from game_engine.runtime.results import RunReport
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.experience.parsing import resolve
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.game import Record


def _execute(args: list[str] | None) -> RunReport[Record] | None:
    result = resolve(args, GameApplication())
    if isinstance(result, TextResult):
        sys.stdout.write(result.text)
        return None
    match = result.match
    state = MatchState(match.information, match.catalogue, match.history_limit)
    if result.format == "json":
        presentation = JsonResultsPresentation
    elif result.log_level == "turns":
        sys.stdout.write(PlainMatchInformationView().present(match.information))
        presentation = ExperiencePresentation
    else:
        presentation = ResultsPresentation
    plan = match.build(
        sys.stdin,
        sys.stdout,
        ExperiencePresentationFactory(match.labels, state, presentation),
        PlaybackControl(result.pace_seconds),
    )
    state.bind(plan.context.session)
    return plan.run()


def _main(args: list[str] | None) -> int:
    try:
        report = _execute(args)
    except (SettingsError, ValidationError) as exc:
        write_diagnostic(f"Configuration error: {exc}")
        return 2
    except (OSError, UnicodeError) as exc:
        write_diagnostic(f"Terminal error: {exc}")
        return 1
    if report is None:
        return 0
    for diagnostic in report.diagnostics:
        write_diagnostic(diagnostic.message)
    return exit_code(report)


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _main(args))
