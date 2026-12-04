"""Failed delivery never masquerades as a complete dataset."""

from collections.abc import Hashable

from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RunReport


class TrajectoryBuildError[ActionT: Hashable](RuntimeError):
    def __init__(
        self,
        report: RunReport[Transition[MatrixObservation[ActionT], ActionT]],
        committed: tuple[Transition[MatrixObservation[ActionT], ActionT], ...],
    ) -> None:
        super().__init__(
            "trajectory delivery or cleanup failed; no complete artifact was published"
        )
        self.report = report
        self.committed = committed


class TrajectoryConstructionError[ActionT: Hashable](RuntimeError):
    def __init__(
        self, committed: tuple[Transition[MatrixObservation[ActionT], ActionT], ...]
    ) -> None:
        super().__init__(
            "trajectory policy construction or ownership failed; no complete artifact was published"
        )
        self.committed = committed
