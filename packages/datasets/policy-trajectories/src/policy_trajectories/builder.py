"""Build fresh segments, preserving fixed-parameter policy context only within each."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override
from uuid import uuid4

from dataset_support.base import DatasetBuilder
from dataset_support.frozen_history import FrozenHistory
from dataset_support.limits import DEFAULT_LIMITS, DatasetLimits
from dataset_support.materialized import MaterializedRound
from dataset_support.models import DatasetArtifact, HistoryExtent
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.validation import require_count
from policy_trajectories.base import TrajectoryPolicyFactory
from policy_trajectories.errors import TrajectoryBuildError, TrajectoryConstructionError
from policy_trajectories.instances import PolicyInstances
from policy_trajectories.materializer import materialize_segment
from policy_trajectories.provenance import TrajectoryProvenance
from policy_trajectories.validation import validate_trajectory
from policy_trajectories.versions import generation_versions


@dataclass(frozen=True, slots=True)
class PolicyTrajectoriesBuilder[ActionT: Hashable](
    DatasetBuilder[
        MaterializedRound[MatrixObservation[ActionT], ActionT],
        TrajectoryProvenance[ActionT],
    ]
):
    specification: MatrixSpecification[ActionT]
    factories: PlayerPair[TrajectoryPolicyFactory[ActionT]]
    segments: int
    rounds_per_segment: int
    seed: int
    limits: DatasetLimits = DEFAULT_LIMITS

    def __post_init__(self) -> None:
        require_count(self.segments, minimum=1, name="segments")
        require_count(self.rounds_per_segment, minimum=1, name="rounds per segment")
        require_count(self.seed, minimum=0, name="trajectory seed")
        self.limits.require(self.segments * self.rounds_per_segment)

    @override
    def build(
        self,
    ) -> DatasetArtifact[
        MaterializedRound[MatrixObservation[ActionT], ActionT],
        TrajectoryProvenance[ActionT],
    ]:
        contexts = tuple(
            SessionContext(SessionId(uuid4()), self.seed + index)
            for index in range(self.segments)
        )
        provenance = TrajectoryProvenance(
            self.specification,
            contexts,
            self.rounds_per_segment,
            self.seed,
            PlayerPair(self.factories.first.recipe, self.factories.second.recipe),
            generation_versions(),
        )
        instances = PolicyInstances[ActionT]()
        collected: list[MaterializedRound[MatrixObservation[ActionT], ActionT]] = []
        for segment, context in enumerate(contexts):
            try:
                collected.extend(
                    materialize_segment(
                        self.specification,
                        context,
                        self.rounds_per_segment,
                        self.factories,
                        instances,
                        self.seed + 2 * segment,
                        collected,
                    )
                )
            except TrajectoryBuildError:
                raise
            except Exception as error:
                raise TrajectoryConstructionError(
                    tuple(item.transition for item in collected)
                ) from error
        records = tuple(collected)
        validate_trajectory(records, provenance)
        return DatasetArtifact(
            FrozenHistory(records),
            HistoryExtent(len(records), len(records)),
            provenance,
        )
