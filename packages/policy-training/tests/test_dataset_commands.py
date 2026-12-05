"""Actual typed console commands train, checkpoint and evaluate a source snapshot."""

import json
from pathlib import Path

import pytest

from dataset_support.series.partition_settings import PartitionSettings, SliceSettings
from dataset_support.series.settings import ActionSeriesSettings
from dataset_support.series.source import SourceReference
from fixed_actions.builder import FixedActionsBuilder
from policy_support.artifacts.text import TextActions
from policy_training.cli import main
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from rps_policy_support.training.dataset import RpsDatasetExperiment


@pytest.mark.parametrize(
    "command", ["evaluate-dataset-frozen", "evaluate-dataset-adaptive"]
)
def test_dataset_cli_commands_write_qualified_outputs(
    tmp_path: Path, command: str
) -> None:
    history = (
        FixedActionsBuilder(STANDARD_GAME.catalogue, Gesture.ROCK, 12).build().history
    )
    source = ActionSeriesSettings.from_history(
        history,
        STANDARD_GAME.catalogue,
        SourceReference("fixed", "rock-v1"),
        TextActions[Gesture](),
    )
    settings = RpsDatasetExperiment(
        source=source,
        partitions=PartitionSettings(
            train=SliceSettings(start=0, stop=6),
            validation=SliceSettings(start=6, stop=9),
            test=SliceSettings(start=9, stop=12),
        ),
        rounds=3,
    )
    configuration = settings.model_dump_json()
    table, checkpoint, report = (
        tmp_path / filename
        for filename in ("table.json", "checkpoint.json", "report.json")
    )
    assert (
        main(
            [
                "train",
                "--experiment",
                configuration,
                "--segments",
                "2",
                "--table",
                str(table),
                "--checkpoint",
                str(checkpoint),
                "--report",
                str(report),
            ]
        )
        == 0
    )
    assert json.loads(report.read_text())["next_segment"] == 2
    held_out = tmp_path / "held-out.json"
    assert (
        main(
            [
                command,
                "--experiment",
                configuration,
                "--partition",
                "TEST",
                "--table",
                str(table),
                "--report",
                str(held_out),
                "--seeds",
                "[101]",
            ]
        )
        == 0
    )
    output = json.loads(held_out.read_text())
    assert output["partition"] == "test"
    assert output["results"][0]["start"] == 9
    assert output["results"][0]["source_digest"] == source.digest
