"""Parameter editors retain their declared widget and scalar value contract."""

from typing import Protocol

from textual.widget import Widget

from game_cli.library.creation.models import ParameterValue, PolicyParameter


class ParameterControl[WidgetT: Widget](Protocol):
    @property
    def field(self) -> PolicyParameter: ...
    @property
    def widget(self) -> WidgetT: ...
    def read(self) -> ParameterValue: ...
