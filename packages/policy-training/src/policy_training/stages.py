"""Training extends the shared callback mechanism with concrete stage identities."""

from enum import StrEnum
from typing import override

from game_engine.contracts.middleware.models import Invocation
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.samples import Operation


class TrainingStage(StrEnum):
    RESET = "training_reset"
    DECISION = "training_decision"
    ENCODING = "training_action_encoding"
    COLLECTION = "training_collection"
    UPDATE = "training_update"
    FEEDBACK = "training_feedback"
    SEGMENT = "training_segment"
    CLEANUP = "training_cleanup"


class TrainingStageLabeler(StageLabeler[TrainingStage]):
    @override
    def label(self, invocation: Invocation[TrainingStage], /) -> Operation:
        return _LABELS[invocation.stage]


_LABELS = {
    TrainingStage.RESET: Operation.RESET,
    TrainingStage.DECISION: Operation.POLICY_DECISION,
    TrainingStage.ENCODING: Operation.ACTION_ENCODING,
    TrainingStage.COLLECTION: Operation.COLLECTION,
    TrainingStage.UPDATE: Operation.LEARNER_UPDATE,
    TrainingStage.FEEDBACK: Operation.FEEDBACK,
    TrainingStage.SEGMENT: Operation.SESSION,
    TrainingStage.CLEANUP: Operation.CLEANUP,
}
