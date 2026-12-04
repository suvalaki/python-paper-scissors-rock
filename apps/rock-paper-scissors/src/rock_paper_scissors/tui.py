"""Run the concrete game with the optional widget view composition."""

from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.terminal import run_terminal, write_diagnostic
from rock_paper_scissors.application import GameApplication


def main(args: list[str] | None = None) -> int:
    def execute() -> int:
        from rock_paper_scissors.entrypoints import AppExtra, available, missing

        if not available(AppExtra.TUI):
            return missing(AppExtra.TUI)
        from game_cli.tui.application import MatrixTui
        from game_cli.tui.game_view import TuiGameView
        from game_cli.tui.history_view import TuiHistoryView
        from game_cli.tui.settings import TuiSettings
        from game_cli.tui.status_view import TuiStatusView
        from game_cli.tui.views import TuiViews
        from rock_paper_scissors.definition import LABELS
        from rock_paper_scissors.game import Gesture

        application = GameApplication()
        try:
            command = application.configure(args)
            settings = TuiSettings()
        except (SettingsError, ValidationError) as failure:
            write_diagnostic(f"Configuration error: {failure}")
            return 2
        views = TuiViews(
            TuiGameView(LABELS), TuiHistoryView(LABELS), TuiStatusView[Gesture]()
        )
        return (
            MatrixTui(
                application, command, views, settings, "Rock Â· Paper Â· Scissors"
            ).run()
            or 0
        )

    return run_terminal(execute)


if __name__ == "__main__":
    raise SystemExit(main())
