"""Map engine stage metadata to benchmark operation identities."""

from typing import override

from game_engine.contracts.middleware.models import (
    Invocation,
    PlayerScope,
    RuntimeStage,
)
from game_engine.domain.players import PlayerPair
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.samples import Operation

_POLICY_OPERATIONS = PlayerPair(Operation.POLICY_DECISION, Operation.POLICY_DECISION)


class RuntimeStageLabeler(StageLabeler[RuntimeStage]):
    def __init__(
        self,
        participant_operations: PlayerPair[Operation] = _POLICY_OPERATIONS,
    ) -> None:
        self._participants = participant_operations

    @override
    def label(self, invocation: Invocation[RuntimeStage], /) -> Operation:
        if invocation.stage is RuntimeStage.DECISION:
            if not isinstance(invocation.scope, PlayerScope):
                raise ValueError("decision timing requires a player scope")
            return self._participants.for_player(invocation.scope.player)
        return _RUNTIME_LABELS[invocation.stage]


_RUNTIME_LABELS: dict[RuntimeStage, Operation] = {
    RuntimeStage.SESSION: Operation.SESSION,
    RuntimeStage.HISTORY_CREATE: Operation.HISTORY_CREATE,
    RuntimeStage.HISTORY_READ: Operation.HISTORY_READ,
    RuntimeStage.RESET: Operation.RESET,
    RuntimeStage.TRANSITION: Operation.TRANSITION,
    RuntimeStage.HISTORY_APPEND: Operation.HISTORY_APPEND,
    RuntimeStage.FEEDBACK: Operation.FEEDBACK,
    RuntimeStage.RENDER: Operation.RENDER,
    RuntimeStage.ROUND: Operation.ROUND,
    RuntimeStage.CLEANUP: Operation.CLEANUP,
}
