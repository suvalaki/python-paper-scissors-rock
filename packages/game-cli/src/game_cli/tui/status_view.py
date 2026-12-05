"""Canonical outcome presentation in a dedicated screen panel."""

from collections.abc import Hashable

from game_cli.game import Outcome
from game_cli.tui.text_view import TextualView
from game_cli.views.status import PlainStatusView


class TuiStatusView[ActionT: Hashable](TextualView[Outcome[ActionT]]):
    def __init__(self) -> None:
        super().__init__(PlainStatusView[ActionT](), "Status", "status-view")
