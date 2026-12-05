"""Driver-owned outcomes stay separate from permitted model observations."""

from dataclasses import dataclass
from datetime import datetime

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class PredictionExample[ObservationT, TargetT]:
    ordinal: int
    identifier: str
    observation: ObservationT
    successor: ObservationT
    target: TargetT
    target_at: datetime
    decision_at: datetime

    def __post_init__(self) -> None:
        require_count(self.ordinal, minimum=0, name="example ordinal")
        if not self.identifier:
            raise ValueError("prediction examples require an ordinal and identifier")
        if self.target_at.utcoffset() is None or self.decision_at.utcoffset() is None:
            raise ValueError("prediction target timestamps must be timezone aware")
        if self.target_at <= self.decision_at:
            raise ValueError("prediction outcome must follow its decision cutoff")
