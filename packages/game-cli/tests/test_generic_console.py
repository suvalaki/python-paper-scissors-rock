"""A different matrix and integer enum exercise every reusable console boundary."""

import io
import subprocess
import sys
from enum import IntEnum
from typing import override

import pytest
from pydantic_settings import CliSubCommand

from fixed_policy.settings import FixedPolicySettings
from game_cli.application import GameApplication
from game_cli.callbacks.events import GameCallbackEvent
from game_cli.commands.play import PlayCommand
from game_cli.configuration.settings import SettingsConfiguration
from game_cli.definition import MatrixConsoleDefinition
from game_cli.labels.catalogue import CatalogueLabels
from game_cli.opponent import ConfiguredOpponent
from game_cli.parsing.catalogue import CatalogueInputParser
from game_cli.rendering.plain import PlainPresentationFactory
from game_cli.settings import GameSettings, PlayArguments
from game_cli.views.collection import ConsoleViews
from game_cli.views.game import PlainGameView
from game_cli.views.history import PlainHistoryView
from game_cli.views.status import PlainStatusView
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import RoundCommitted
from game_engine.contracts.callbacks.base import Callback
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.specification import MatrixSpecification


class Direction(IntEnum):
    NORTH = 10
    EAST = 20
    SOUTH = 30
    WEST = 40


class DirectionCommand(PlayCommand[Direction]):
    opponent: FixedPolicySettings[Direction]

    @override
    def build_opponent(
        self, catalogue: ChoiceCatalogue[Direction], seed: int | None = None
    ) -> ConfiguredOpponent[Direction]:
        return ConfiguredOpponent(self.opponent.build(catalogue, seed), ())


class DirectionArguments(PlayArguments[Direction]):
    fixed: CliSubCommand[FixedPolicySettings[Direction]]

    @override
    def to_command(self) -> DirectionCommand:
        assert self.fixed is not None
        return DirectionCommand(rounds=self.rounds, seed=self.seed, opponent=self.fixed)


class DirectionSettings(GameSettings[Direction]):
    play: CliSubCommand[DirectionArguments]


class Committed(Callback[GameCallbackEvent[Direction]]):
    def __init__(self) -> None:
        self.actions: list[Direction] = []

    @override
    def on_event(self, event: GameCallbackEvent[Direction], /) -> None:
        if isinstance(event, RoundCommitted):
            self.actions.append(event.record.players.first.action)


def test_integer_enum_configuration_views_parsing_callbacks_and_rewards() -> None:
    actions = tuple(Direction)
    spec = MatrixSpecification(
        ChoiceCatalogue(actions),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
    )
    labels = CatalogueLabels(spec.catalogue, ("north", "east", "south", "west"))
    views = ConsoleViews(
        PlainGameView(labels), PlainHistoryView(labels), PlainStatusView[Direction]()
    )
    events = Committed()
    app = GameApplication(
        MatrixConsoleDefinition(
            spec, CatalogueInputParser(labels), PlainPresentationFactory(views)
        ),
        SettingsConfiguration(DirectionSettings),
        CallbackDispatcher[GameCallbackEvent[Direction]]((events,)),
    )
    command = app.configure(["play", "--rounds", "2", "fixed", "--choice", "20"])
    restored = DirectionCommand.model_validate_json(command.model_dump_json())
    assert restored.opponent.choice is Direction.EAST
    output = io.StringIO()
    report = app.play(restored, io.StringIO("invalid\n WEST \n1\n"), output)
    assert isinstance(report.outcome, CompletedSession)
    assert events.actions == [Direction.WEST, Direction.NORTH]
    assert "4=west" in output.getvalue()
    assert "you=west, computer=east -> win" in output.getvalue()
    assert "you=1, computer=-1" in output.getvalue()


@pytest.mark.parametrize(
    "names", [("left", "LEFT"), ("q", "right"), ("1", "right"), ("", "right")]
)
def test_ambiguous_action_labels_fail_before_play(names: tuple[str, ...]) -> None:
    with pytest.raises(ValueError):
        CatalogueLabels(ChoiceCatalogue((10, 20)), names)


def test_shared_imports_and_migration_message_do_not_import_the_app() -> None:
    code = (
        "import sys; import game_cli.application, game_cli.settings, game_benchmarks.worker, "
        "sys; "
        "assert not any(k.startswith(('rock_paper_scissors','textual','torch','skrl')) for k in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    training = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import policy_training.settings.experiments; assert not any(k.startswith(('rock_paper_scissors', 'textual')) for k in sys.modules)",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert training.returncode == 0, training.stderr
    migration = subprocess.run(
        [sys.executable, "-m", "game_cli"], capture_output=True, text=True, check=False
    )
    assert migration.returncode == 2
    assert "python -m rock_paper_scissors" in migration.stderr
