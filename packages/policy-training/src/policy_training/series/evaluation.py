"""Held-out series use fresh cursors and cold contexts for each evaluation segment."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.artifacts.models import InferenceArtifact
from policy_support.tabular.metadata import TableMetadata
from policy_training.actors.coverage import CoverageActor
from policy_training.collection import SegmentDriver
from policy_training.evaluation import EvaluationParticipant
from policy_training.seeds import derived_seed
from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import HeldOutPartition, SeriesSlice
from policy_training.series.source import ActionSeries
from policy_training.settings.dataset import DatasetExperiment

if TYPE_CHECKING:
    from policy_training.actors.base import CollectionActor


@dataclass(frozen=True, slots=True)
class DatasetEvaluationResult:
    behavior: str
    source_digest: str
    partition: HeldOutPartition
    seed: int
    start: int
    stop: int
    rounds: int
    total_reward: float
    visited_state_actions: int


def evaluate_dataset(
    settings: DatasetExperiment,
    artifact: InferenceArtifact[str],
    partition: HeldOutPartition,
    seeds: tuple[int, ...],
    behavior: EvaluationParticipant,
) -> tuple[DatasetEvaluationResult, ...]:
    _require_evaluation(settings, artifact, seeds)
    series = settings.source.series()
    interval = settings.partitions.plan().held_out(partition)
    return tuple(
        _evaluate_segment(
            settings,
            artifact,
            partition,
            SeriesSlice(start, start + settings.rounds),
            seed,
            behavior,
            series,
        )
        for seed in seeds
        for start in range(interval.start, interval.stop, settings.rounds)
    )


def _require_evaluation(
    settings: DatasetExperiment,
    artifact: InferenceArtifact[str],
    seeds: tuple[int, ...],
) -> None:
    if not seeds or len(set(seeds)) != len(seeds) or settings.seed in seeds:
        raise ValueError("dataset evaluation requires distinct held-out seeds")
    for seed in seeds:
        derived_seed(seed, 0, "dataset-evaluation")
    if (
        artifact.algorithm.value != settings.learner.kind
        or artifact.parameters != settings.learner.parameters()
    ):
        raise ValueError("evaluation must match the source algorithm/parameters")
    options = settings.learner.options()
    metadata = TableMetadata(
        settings.specification(),
        settings.player,
        options.space(settings.specification().catalogue).shape,
        options.objective,
    )
    artifact.table.metadata.require_compatible(metadata)


def _evaluate_segment(
    settings: DatasetExperiment,
    artifact: InferenceArtifact[str],
    partition: HeldOutPartition,
    interval: SeriesSlice,
    seed: int,
    behavior: EvaluationParticipant,
    series: ActionSeries[str],
) -> DatasetEvaluationResult:
    spec = settings.specification()
    primary = CoverageActor(behavior.actor(settings, artifact, seed))
    peer: CollectionActor[str] = SeriesActor(series, interval)
    actors: PlayerPair[CollectionActor[str]] = (
        PlayerPair(primary, peer)
        if settings.player is PlayerId.FIRST
        else PlayerPair(peer, primary)
    )
    result = SegmentDriver(
        MatrixEnvironment(ZeroSumMatrixRules(spec)),
        spec,
        settings.learner.options().space(spec.catalogue),
        settings.rounds,
        actors,
    ).run(derived_seed(seed, interval.start, "dataset-evaluation-environment"))
    return DatasetEvaluationResult(
        behavior.identity,
        settings.source.digest,
        partition,
        seed,
        interval.start,
        interval.stop,
        result.rounds,
        result.rewards.for_player(settings.player),
        len(primary.visited),
    )
