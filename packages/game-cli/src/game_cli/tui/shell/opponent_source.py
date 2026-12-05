"""Choose a policy or a bounded slice of recorded opponent actions."""

from collections.abc import Hashable
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Checkbox, Input, Label, Select

from game_cli.playback.arguments import DatasetPlaybackArguments
from game_cli.tui.shell.policy_picker import PolicyPicker


class OpponentSource[ActionT: Hashable](Vertical):
    DEFAULT_CSS = """
    OpponentSource, OpponentSource #dataset-fields { height: auto; }
    OpponentSource #dataset-range { height: auto; }
    OpponentSource #dataset-range Vertical { height: auto; width: 1fr; }
    OpponentSource #dataset-range Vertical:first-child { margin-right: 1; }
    """

    def __init__(self, policy: PolicyPicker[ActionT]) -> None:
        super().__init__()
        self.policy = policy
        self.use_dataset = Checkbox("Use a recorded dataset", id="use-dataset")
        self.partition = Select[str](
            [
                ("All records", "all"),
                ("Train", "train"),
                ("Validation", "validation"),
                ("Test", "test"),
            ],
            value="all",
            allow_blank=False,
            id="dataset-partition",
        )

    @override
    def compose(self) -> ComposeResult:
        yield self.use_dataset
        yield self.policy
        with Vertical(id="dataset-fields"):
            yield Label("Dataset file")
            yield Input(placeholder="Path to action series JSON", id="dataset-path")
            with Horizontal(id="dataset-range"):
                with Vertical():
                    yield Label("Partition")
                    yield self.partition
                with Vertical():
                    yield Label("Start offset (0 = first move)")
                    yield Input("0", id="dataset-start", type="integer")

    def on_mount(self) -> None:
        self.query_one("#dataset-fields").display = self.use_dataset.value

    @on(Checkbox.Changed, "#use-dataset")
    def source_changed(self, event: Checkbox.Changed) -> None:
        self.policy.display = not event.value
        self.query_one("#dataset-fields").display = event.value

    def recording(self) -> DatasetPlaybackArguments | None:
        if not self.use_dataset.value:
            return None
        path = self.query_one("#dataset-path", Input).value.strip()
        if not path:
            raise ValueError("Enter a dataset file.")
        return DatasetPlaybackArguments.model_validate(
            {
                "dataset": path,
                "partition": None
                if self.partition.value == "all"
                else self.partition.value,
                "start": self.query_one("#dataset-start", Input).value,
            }
        )
