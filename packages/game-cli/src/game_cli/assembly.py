"""Convenience functions retain the explicitly assembled application's types."""

from collections.abc import Hashable

from game_cli.application import GameApplication
from game_cli.commands.play import PlayCommand
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.game import Observation, Record
from game_engine.domain.state import MatrixState
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan


def build_game[ActionT: Hashable](
    application: GameApplication[ActionT],
    command: PlayCommand[ActionT],
    source: TextInput,
    output: TextOutput,
) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]:
    return application.build(command, source, output)


def play_game[ActionT: Hashable](
    application: GameApplication[ActionT],
    command: PlayCommand[ActionT],
    source: TextInput,
    output: TextOutput,
) -> RunReport[Record[ActionT]]:
    return application.play(command, source, output)
