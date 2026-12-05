"""The home widget specializes the same welcome formatter as the CLI."""

from game_cli.experience.models import Welcome
from game_cli.tui.shell.welcome_text import CompactWelcomeView
from game_cli.tui.text_view import TextualView


class TuiWelcomeView(TextualView[Welcome]):
    def __init__(self) -> None:
        super().__init__(CompactWelcomeView(), "Welcome", "welcome-view")
