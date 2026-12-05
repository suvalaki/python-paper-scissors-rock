"""Finite-choice parameters use an actual selector rather than free-form JSON."""

from typing import override

from textual.widgets import Select

from game_cli.library.creation.choice import ChoiceParameter
from game_cli.library.creation.models import ParameterValue
from game_cli.tui.shell.creation.base import ParameterControl


class ChoiceParameterControl(ParameterControl[Select[str]]):
    def __init__(self, field: ChoiceParameter, identity: str) -> None:
        self._field = field
        self._widget = Select[str](
            [(choice, choice) for choice in field.choices],
            value=field.initial if field.initial else Select.NULL,
            id=identity,
        )

    @property
    @override
    def field(self) -> ChoiceParameter:
        return self._field

    @property
    @override
    def widget(self) -> Select[str]:
        return self._widget

    @override
    def read(self) -> ParameterValue:
        value = self.widget.value
        return ParameterValue(self.field.name, value if isinstance(value, str) else "")
