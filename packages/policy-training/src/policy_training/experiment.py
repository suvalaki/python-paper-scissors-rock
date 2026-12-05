"""Safe segment boundaries delimit checkpoints; uncertain failures cannot resume."""

from enum import Enum, auto
from typing import Self

from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.domain.validation import require_count
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.middleware.noop import NoopMiddleware
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_training.assembly import make_plan
from policy_training.collection import SegmentDriver, SegmentResult
from policy_training.seeds import derived_seed
from policy_training.settings.experiments import ExperimentSettings
from policy_training.stages import TrainingStage
from skrl_policy_support.snapshots import BackendSnapshot

_PLAIN = NoopMiddleware[TrainingStage]()


class ExperimentStatus(Enum):
    READY = auto()
    ACTIVE = auto()
    FAULTED = auto()


class Experiment:
    def __init__(self, settings: ExperimentSettings) -> None:
        self.settings = settings
        self.plan = make_plan(settings)
        self.status = ExperimentStatus.READY
        self.next_segment = 0

    def train(
        self, segments: int, middleware: OperationMiddleware[TrainingStage] = _PLAIN
    ) -> tuple[SegmentResult, ...]:
        require_count(segments, minimum=1, name="segments")
        self.require_boundary()
        self.plan.require_segments(self.next_segment, segments)
        self.status = ExperimentStatus.ACTIVE
        results: list[SegmentResult] = []
        try:
            for _ in range(segments):
                results.append(self._segment(middleware))
                self.next_segment += 1
        except BaseException:
            self.status = ExperimentStatus.FAULTED
            raise
        self.status = ExperimentStatus.READY
        return tuple(results)

    def _segment(self, middleware: OperationMiddleware[TrainingStage]) -> SegmentResult:
        specification = self.settings.specification()
        environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
        space = self.settings.learner.options().space(specification.catalogue)
        driver = SegmentDriver(
            environment,
            specification,
            space,
            self.settings.rounds,
            self.plan.actors(self.next_segment),
            middleware,
        )
        return driver.run(
            derived_seed(self.settings.seed, self.next_segment, "environment")
        )

    def snapshots(self) -> tuple[BackendSnapshot[str], ...]:
        self.require_boundary()
        return self.plan.snapshots()

    def require_boundary(self) -> None:
        if self.status is not ExperimentStatus.READY:
            raise RuntimeError("a confirmed healthy segment boundary is required")

    @classmethod
    def restored(
        cls,
        settings: ExperimentSettings,
        snapshots: tuple[BackendSnapshot[str], ...],
        next_segment: int,
    ) -> Self:
        require_count(next_segment, minimum=0, name="next segment")
        if any(
            snapshot.updates != next_segment * settings.rounds for snapshot in snapshots
        ):
            raise ValueError("checkpoint counters do not match completed segments")
        candidate = cls(settings)
        candidate.plan.require_segments(next_segment, 0)
        candidate.plan.restore(snapshots)
        candidate.next_segment = next_segment
        return candidate
