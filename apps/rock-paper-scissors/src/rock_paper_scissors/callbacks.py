"""The application specializes the shared callback contract."""

from game_cli.callbacks.events import ConsoleStage as ConsoleStage
from game_cli.callbacks.events import GameCallbackEvent as MatrixCallbackEvent
from rock_paper_scissors.game import Gesture

type GameCallbackEvent = MatrixCallbackEvent[Gesture]
