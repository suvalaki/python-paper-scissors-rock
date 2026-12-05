"""Finite histories train/export/resume through the existing online learners."""

import json
from pathlib import Path
from typing import Literal

import pytest

from dataset_support import FrozenHistory
from dataset_support.models import ActionPoint
from dataset_support.series.partition_settings import PartitionSettings, SliceSettings
from dataset_support.series.partitions import HeldOutPartition
from dataset_support.series.settings import ActionSeriesSettings
from dataset_support.series.source import SourceReference
from fixed_actions.builder import FixedActionsBuilder
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.artifacts.tables import load_table
from policy_support.artifacts.text import TextActions
from policy_training.checkpoints import export_primary, load_checkpoint, save_checkpoint
from policy_training.evaluation import AdaptiveEvaluation, FrozenEvaluation
from policy_training.experiment import Experiment
from policy_training.series.evaluation import evaluate_dataset
from policy_training.settings.dataset import DatasetExperiment
from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from rps_policy_support.training.dataset import RpsDatasetExperiment
from seeded_random_actions.builder import SeededRandomActionsBuilder


def configuration(
    learner: QLearningLearner | SarsaLearner,
    position: Literal["first", "second"],
    provider: Literal["fixed", "random"],
) -> RpsDatasetExperiment:
    catalogue = STANDARD_GAME.catalogue
    reader = (
        FixedActionsBuilder(catalogue, Gesture.ROCK, 18).build().history
        if provider == "fixed"
        else SeededRandomActionsBuilder(catalogue, 18, 42).build().history
    )
    source = ActionSeriesSettings.from_history(
        reader,
        catalogue,
        SourceReference(provider, "fixture-v1"),
        TextActions[Gesture](),
    )
    partitions = PartitionSettings(
        train=SliceSettings(start=0, stop=12),
        validation=SliceSettings(start=12, stop=15),
        test=SliceSettings(start=15, stop=18),
    )
    return RpsDatasetExperiment(
        source=source,
        partitions=partitions,
        rounds=3,
        learner=learner,
        position=position,
    )


@pytest.mark.parametrize(
    "learner",
    [QLearningLearner(history=1, epsilon=0.5), SarsaLearner(history=1, epsilon=0.5)],
)
@pytest.mark.parametrize("position", ["first", "second"])
@pytest.mark.parametrize("provider", ["fixed", "random"])
def test_sources_train_export_and_resume_exactly(
    tmp_path: Path,
    learner: QLearningLearner | SarsaLearner,
    position: Literal["first", "second"],
    provider: Literal["fixed", "random"],
) -> None:
    config = configuration(learner, position, provider)
    whole, split = Experiment(config), Experiment(config)
    expected = whole.train(4)
    assert split.train(2) == expected[:2]
    path = tmp_path / "checkpoint.json"
    save_checkpoint(path, split)
    resumed = load_checkpoint(path)
    assert isinstance(resumed.settings, DatasetExperiment)
    assert resumed.settings.source.digest == config.source.digest
    assert resumed.train(2) == expected[2:]
    assert resumed.snapshots() == whole.snapshots()
    assert resumed.snapshots()[0].updates == 12
    table = tmp_path / "table.json"
    export_primary(table, resumed)
    artifact = load_table(
        table, config.specification(), config.player, TextActions[str]()
    )
    assert artifact.table == resumed.snapshots()[0].table
    before = resumed.snapshots()
    for behavior in (FrozenEvaluation(), AdaptiveEvaluation()):
        validation = evaluate_dataset(
            config, artifact, HeldOutPartition.VALIDATION, (101,), behavior
        )
        test = evaluate_dataset(
            config, artifact, HeldOutPartition.TEST, (101,), behavior
        )
        assert validation[0].start == 12 and validation[0].stop == 15
        assert test[0].start == 15 and test[0].stop == 18
        assert test == evaluate_dataset(
            config, artifact, HeldOutPartition.TEST, (101,), behavior
        )
    assert resumed.snapshots() == before


def test_exhaustion_preflight_does_not_partially_train_or_fault() -> None:
    experiment = Experiment(configuration(QLearningLearner(), "second", "fixed"))
    before = experiment.snapshots()
    with pytest.raises(ValueError, match="exhaust"):
        experiment.train(5)
    assert experiment.snapshots() == before
    assert experiment.next_segment == 0
    experiment.train(4)
    with pytest.raises(ValueError, match="exhaust"):
        experiment.train(1)
    experiment.require_boundary()


def test_changed_source_in_checkpoint_is_rejected(tmp_path: Path) -> None:
    experiment = Experiment(configuration(SarsaLearner(), "first", "fixed"))
    experiment.train(1)
    path = tmp_path / "checkpoint.json"
    save_checkpoint(path, experiment)
    data = json.loads(path.read_text())
    data["configuration"]["source"]["actions"][0] = "paper"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="digest"):
        load_checkpoint(path)


def test_future_partition_values_cannot_change_training_prefix() -> None:
    config = configuration(SarsaLearner(history=1, epsilon=0.5), "first", "random")
    changed = tuple(
        "paper" if value != "paper" else "rock" for value in config.source.actions[12:]
    )
    reader = FrozenHistory(
        tuple(
            ActionPoint(index, action)
            for index, action in enumerate(config.source.actions[:12] + changed)
        )
    )
    source = ActionSeriesSettings.from_history(
        reader,
        ChoiceCatalogue(config.actions),
        config.source.source,
        TextActions[str](),
    )
    assert source.digest != config.source.digest
    first, second = (
        Experiment(config),
        Experiment(config.model_copy(update={"source": source})),
    )
    assert first.train(4) == second.train(4)
    assert first.snapshots() == second.snapshots()
