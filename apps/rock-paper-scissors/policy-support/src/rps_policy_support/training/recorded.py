"""Application bindings inject datasets, feature projections and explicit reward strategies."""

from dataclasses import replace
from functools import partial

from game_pettingzoo.prediction.accuracy import AccuracyRule
from game_pettingzoo.prediction.encoding import ArrayProjection
from game_pettingzoo.prediction.matrix import MatrixOutcomeRule
from game_pettingzoo.prediction.recorded import RecordedPredictionEnv
from neural_policy_support.projection import ContextProjection
from policy_training.neural.partitions import (
    ChronologicalSettings,
    DatasetSplits,
    period,
)
from policy_training.neural.tasks import Experiment
from rps_game_definition.game import STANDARD_GAME
from rps_policy_support.dataset_bindings import dataset_configuration
from stock_close_actions.bands import DirectionBand

DEFAULT_PARTITIONS = ChronologicalSettings()


def forecast_experiment(
    dataset: str,
    projection: ContextProjection,
    partitions: ChronologicalSettings = DEFAULT_PARTITIONS,
) -> Experiment:
    artifact = dataset_configuration(dataset).build(projection.window)
    examples = artifact.history.snapshot()
    ranges = partitions.ranges(len(examples))
    projection.encode(examples[0].observation)
    make = partial(
        RecordedPredictionEnv,
        examples,
        ArrayProjection(projection),
        AccuracyRule(tuple(DirectionBand)),
        vocabulary_size=projection.tokenizer.vocabulary_size,
    )
    provenance = artifact.provenance
    report = DatasetSplits(
        period(examples, *ranges[0]),
        period(examples, *ranges[1]),
        period(examples, *ranges[2]),
        dataset,
        provenance.source_sha256,
        provenance.schema_sha256,
        provenance.examples_sha256,
        projection.identity,
    )
    ablation = (
        partial(
            RecordedPredictionEnv,
            examples,
            ArrayProjection(replace(projection, text=())),
            AccuracyRule(tuple(DirectionBand)),
            *ranges[2],
            vocabulary_size=projection.tokenizer.vocabulary_size,
        )
        if projection.text
        else None
    )
    identity = projection.compatibility_identity(
        examples[0].observation.schema, "prediction"
    )
    return Experiment(
        partial(make, *ranges[0]),
        partial(make, *ranges[1]),
        partial(make, *ranges[2]),
        report,
        ablation,
        identity,
        provenance.examples_sha256,
    )


def rps_dataset_experiment(
    dataset: str,
    projection: ContextProjection,
    partitions: ChronologicalSettings = DEFAULT_PARTITIONS,
) -> Experiment:
    artifact = dataset_configuration(dataset).build(projection.window)
    examples = artifact.history.snapshot()
    ranges = partitions.ranges(len(examples))
    projection.encode(examples[0].observation)
    outcome = MatrixOutcomeRule(
        tuple(DirectionBand), STANDARD_GAME.catalogue.actions, STANDARD_GAME
    )
    make = partial(
        RecordedPredictionEnv,
        examples,
        ArrayProjection(projection),
        outcome,
        vocabulary_size=projection.tokenizer.vocabulary_size,
    )
    provenance = artifact.provenance
    report = DatasetSplits(
        period(examples, *ranges[0]),
        period(examples, *ranges[1]),
        period(examples, *ranges[2]),
        dataset,
        provenance.source_sha256,
        provenance.schema_sha256,
        provenance.examples_sha256,
        projection.identity,
        "rps",
    )
    identity = projection.compatibility_identity(examples[0].observation.schema, "rps")
    return Experiment(
        partial(make, *ranges[0]),
        partial(make, *ranges[1]),
        partial(make, *ranges[2]),
        report,
        None,
        identity,
        provenance.examples_sha256,
    )
