"""An injected text/numeric Input edits one declared scalar parameter."""

from typing import override

from textual.widgets import Input

from game_cli.library.creation.integer import IntegerParameter
from game_cli.library.creation.models import ParameterValue
from game_cli.library.creation.number import NumberParameter
from game_cli.library.creation.text import TextParameter
from game_cli.tui.shell.creation.base import ParameterControl


class InputParameterControl(ParameterControl[Input]):
    def __init__(
        self, field: TextParameter | IntegerParameter | NumberParameter, widget: Input
    ) -> None:
        self._field, self._widget = field, widget

    @property
    @override
    def field(self) -> TextParameter | IntegerParameter | NumberParameter:
        return self._field

    @property
    @override
    def widget(self) -> Input:
        return self._widget

    @override
    def read(self) -> ParameterValue:
        return ParameterValue(self.field.name, self.widget.value)
