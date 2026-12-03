"""Console stages carry metadata; only committed engine events reveal choices."""

from enum import StrEnum

from game_cli.game import Gesture, Observation, Record
from game_engine.callbacks.events import (
    OperationEvent,
    RoundCommitted,
    SessionEnded,
)
from game_engine.contracts.middleware.models import RuntimeStage


class ConsoleStage(StrEnum):
    CONFIGURATION = "configuration"
    ASSEMBLY = "assembly"
    PROMPT = "prompt"
    HUMAN_WAIT = "human_wait"
    OUTPUT = "output"
    INPUT_VALIDATION = "input_validation"


type GameCallbackEvent = (
    OperationEvent[RuntimeStage | ConsoleStage]
    | RoundCommitted[Observation, Gesture]
    | SessionEnded[Record]
)
