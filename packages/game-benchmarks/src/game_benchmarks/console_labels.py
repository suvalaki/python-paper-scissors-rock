"""Map application stage identities into the benchmark's operation vocabulary."""

from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_engine.contracts.middleware.models import (
    Invocation,
    RuntimeStage,
)
from game_engine.domain.players import PlayerPair
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation


class ConsoleStageLabeler(StageLabeler[RuntimeStage | ConsoleStage]):
    def __init__(self) -> None:
        self._runtime = RuntimeStageLabeler(
            PlayerPair(Operation.HUMAN_DECISION, Operation.POLICY_DECISION)
        )
        self._console = {
            ConsoleStage.CONFIGURATION: Operation.CONFIGURATION,
            ConsoleStage.ASSEMBLY: Operation.ASSEMBLY,
            ConsoleStage.PROMPT: Operation.PROMPT,
            ConsoleStage.HUMAN_WAIT: Operation.HUMAN_WAIT,
            ConsoleStage.OUTPUT: Operation.OUTPUT,
            ConsoleStage.INPUT_VALIDATION: Operation.INPUT_VALIDATION,
        }

    @override
    def label(
        self, invocation: Invocation[RuntimeStage | ConsoleStage], /
    ) -> Operation | None:
        stage = invocation.stage
        if isinstance(stage, RuntimeStage):
            return self._runtime.label(
                Invocation(
                    invocation.source, invocation.sequence, stage, invocation.scope
                )
            )
        return self._console[stage]
