"""Compatibility functions assemble the same typed game application."""

from game_cli.application import GameApplication
from game_cli.callbacks.events import GameCallbackEvent
from game_cli.commands.play import PlayCommand
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.game import Gesture, Observation, Record
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.domain.state import MatrixState
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan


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
