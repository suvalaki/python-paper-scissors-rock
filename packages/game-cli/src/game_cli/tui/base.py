"""Widget views declare their model and concrete widget capabilities."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from textual.widget import Widget

from game_cli.tui.messages import GameMessage
from game_cli.views.base import View


class TuiView[ModelT, WidgetT: Widget](View[ModelT, None], Protocol):
    @property
    @abstractmethod
    def widget(self) -> WidgetT: ...


class MessageSink[ActionT: Hashable](Protocol):
    @abstractmethod
    def send_game_message(self, message: GameMessage[ActionT], /) -> bool: ...
