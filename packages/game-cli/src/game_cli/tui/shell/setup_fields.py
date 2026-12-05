"""Duration and seed controls are composed into both explicit setup screens."""

from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Checkbox, Input, Label

from game_cli.tui.shell.play_setup_values import PlaySetupValues
from game_engine.duration.base import SessionDuration
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit


class MatchSetupFields(Vertical):
    DEFAULT_CSS = """
    MatchSetupFields .duration-controls { height: 3; align: left middle; }
    MatchSetupFields .duration-controls Label { width: auto; margin: 1 1 0 0; }
    MatchSetupFields .duration-controls Input { width: 10; margin-right: 1; }
    MatchSetupFields .duration-controls Checkbox { width: auto; }
    MatchSetupFields .duration-controls Input:disabled {
        color: $text-disabled; opacity: 45%;
    }
    MatchSetupFields .duration-controls Label:disabled { color: $text-disabled; }
    """

    def __init__(self, continuous_label: str) -> None:
        super().__init__(classes="setup-fields")
        self.continuous_label = continuous_label

    @override
    def compose(self) -> ComposeResult:
        with Horizontal(classes="duration-controls"):
            yield Label("Rounds", id="rounds-label", disabled=True)
            yield Input("3", id="rounds", type="integer", disabled=True)
            yield Checkbox(self.continuous_label, value=True, id="until-exit")
        yield Label("Optional match seed")
        yield Input(
            "", placeholder="Use a fresh random sequence", id="seed", type="integer"
        )

    @on(Checkbox.Changed, "#until-exit")
    def duration_changed(self, event: Checkbox.Changed) -> None:
        self.query_one("#rounds", Input).disabled = event.value
        self.query_one("#rounds-label", Label).disabled = event.value

    def values(self) -> PlaySetupValues:
        values: dict[str, object] = {
            "seed": self.query_one("#seed", Input).value.strip() or None
        }
        if not self.query_one("#until-exit", Checkbox).value:
            values["rounds"] = self.query_one("#rounds", Input).value
        return PlaySetupValues.model_validate(values)

    def set_recorded(self, recorded: bool) -> None:
        self.query_one("#until-exit", Checkbox).label = (
            "To end of dataset" if recorded else self.continuous_label
        )

    def round_limit(self, values: PlaySetupValues) -> int | None:
        return values.rounds if "rounds" in values.model_fields_set else None

    def duration(self, values: PlaySetupValues) -> SessionDuration:
        return (
            UntilExit()
            if self.query_one("#until-exit", Checkbox).value
            else FixedRounds(values.rounds)
        )
