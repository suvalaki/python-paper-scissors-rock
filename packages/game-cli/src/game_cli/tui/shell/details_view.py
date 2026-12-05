"""Selected policy metadata retains its action type through the widget."""

from collections.abc import Hashable

from game_cli.experience.library import PlainPolicyDetailsView
from game_cli.library.models import PolicyDescription
from game_cli.tui.text_view import TextualView


class TuiPolicyDetailsView[ActionT: Hashable](TextualView[PolicyDescription[ActionT]]):
    def __init__(self) -> None:
        super().__init__(PlainPolicyDetailsView(), "Policy details", "policy-details")
