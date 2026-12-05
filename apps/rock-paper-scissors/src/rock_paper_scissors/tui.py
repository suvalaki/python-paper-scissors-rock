"""Run the concrete game with the optional navigable widget composition."""

import sys

from pydantic import ValidationError
from pydantic_settings import SettingsError, get_subcommand

from game_cli.terminal import run_terminal, write_diagnostic


def main(args: list[str] | None = None) -> int:
    def execute() -> int:
        from rock_paper_scissors.entrypoints import AppExtra, available, missing

        if not available(AppExtra.TUI):
            return missing(AppExtra.TUI)
        from game_cli.tui.shell.application import PolicyApplication
        from rock_paper_scissors.experience.parsing import parse, resolve_settings
        from rock_paper_scissors.experience.results import MatchResult
        from rock_paper_scissors.experience.service import RpsExperience

        try:
            settings = parse(args)
            service = RpsExperience(settings.library_configuration())
            command = get_subcommand(settings, is_required=False)
            result = (
                resolve_settings(settings, service=service)
                if command is not None
                else None
            )
        except (SettingsError, ValidationError, OSError, ValueError) as failure:
            write_diagnostic(f"Configuration error: {failure}")
            return 2
        if result is not None and not isinstance(result, MatchResult):
            sys.stdout.write(result.text)
            return 0
        initial = result.match if isinstance(result, MatchResult) else None
        pace = result.pace_seconds if isinstance(result, MatchResult) else 0.0
        return (
            PolicyApplication(service, initial, pace, "Rock · Paper · Scissors").run()
            or 0
        )

    return run_terminal(execute)


if __name__ == "__main__":
    raise SystemExit(main())
