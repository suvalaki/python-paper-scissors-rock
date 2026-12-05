"""The rules widget specializes the shared instructions view."""

from game_cli.experience.instructions import PlainInstructionsView
from game_cli.experience.models import Instructions
from game_cli.tui.text_view import TextualView


class TuiInstructionsView(TextualView[Instructions]):
    def __init__(self) -> None:
        super().__init__(PlainInstructionsView(), "How to play", "instructions-view")
