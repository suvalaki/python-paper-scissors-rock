"""Declared parameter variants select composed editor implementations."""

from textual.widget import Widget
from textual.widgets import Input

from game_cli.library.creation.choice import ChoiceParameter
from game_cli.library.creation.integer import IntegerParameter
from game_cli.library.creation.models import PolicyParameter
from game_cli.library.creation.number import NumberParameter
from game_cli.library.creation.text import TextParameter
from game_cli.tui.shell.creation.base import ParameterControl
from game_cli.tui.shell.creation.choice_control import ChoiceParameterControl
from game_cli.tui.shell.creation.input_control import InputParameterControl


def control(template: str, field: PolicyParameter) -> ParameterControl[Widget]:
    identity = f"create-{template}-{field.name.replace('_', '-')}"
    match field:
        case ChoiceParameter():
            return ChoiceParameterControl(field, identity)
        case IntegerParameter():
            return InputParameterControl(
                field, Input(field.initial, type="integer", id=identity)
            )
        case NumberParameter():
            return InputParameterControl(
                field, Input(field.initial, type="number", id=identity)
            )
        case TextParameter():
            return InputParameterControl(field, Input(field.initial, id=identity))
