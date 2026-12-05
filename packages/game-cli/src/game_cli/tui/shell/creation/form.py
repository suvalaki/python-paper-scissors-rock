"""A form renders only the settings declared by its selected policy template."""

from typing import override

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Label, Static

from game_cli.library.creation.models import ParameterValue, PolicyTemplate
from game_cli.tui.shell.creation.controls import control


class PolicyParameterForm(Vertical):
    def __init__(self, template: PolicyTemplate) -> None:
        super().__init__(id=f"policy-form-{template.id}")
        self.template = template
        self.controls = tuple(
            control(template.id, field) for field in template.parameters
        )

    @override
    def compose(self) -> ComposeResult:
        if not self.controls:
            yield Static(
                "This policy has no additional construction settings.", markup=False
            )
        for editor in self.controls:
            yield Label(editor.field.label)
            yield editor.widget
            yield Static(
                editor.field.description, markup=False, classes="parameter-help"
            )

    def values(self) -> tuple[ParameterValue, ...]:
        return tuple(editor.read() for editor in self.controls)
