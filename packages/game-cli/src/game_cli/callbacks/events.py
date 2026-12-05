"""Console stages carry metadata; only committed engine events reveal choices."""

from collections.abc import Hashable
from enum import StrEnum

from game_cli.game import Observation, Record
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


type GameCallbackEvent[ActionT: Hashable] = (
    OperationEvent[RuntimeStage | ConsoleStage]
    | RoundCommitted[Observation[ActionT], ActionT]
    | SessionEnded[Record[ActionT]]
)
