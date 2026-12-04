"""Concrete convenience functions retain the previous gameplay calling convention."""

from game_cli.contracts.base import TextInput, TextOutput
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.domain.state import MatrixState
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.callbacks import GameCallbackEvent
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture, Observation, Record


def build_game(
    settings: PlayCommand,
    source: TextInput,
    output: TextOutput,
    callbacks: Callbacks[GameCallbackEvent] | None = None,
) -> SessionPlan[MatrixState[Gesture], Observation, Gesture]:
    return GameApplication(callbacks).build(settings, source, output)


def play_game(
    settings: PlayCommand,
    source: TextInput,
    output: TextOutput,
    callbacks: Callbacks[GameCallbackEvent] | None = None,
) -> RunReport[Record]:
    return GameApplication(callbacks).play(settings, source, output)
