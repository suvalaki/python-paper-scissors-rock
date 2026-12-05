"""The game and trainer consume the same bounded, digest-checked action snapshot."""

from pathlib import Path

import pytest

from dataset_support import FrozenHistory
from dataset_support.models import ActionPoint
from dataset_support.series.file import load_action_series
from dataset_support.series.partitions import Partition, SeriesSlice
from dataset_support.series.settings import ActionSeriesSettings
from dataset_support.series.source import SourceReference
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.artifacts.files import write_json
from policy_support.artifacts.text import TextActions


def source() -> ActionSeriesSettings:
    return ActionSeriesSettings.from_history(
        FrozenHistory(tuple(ActionPoint(i, str(i % 2)) for i in range(6))),
        ChoiceCatalogue(("0", "1")),
        SourceReference("fixture", "v1"),
        TextActions[str](),
    )


def test_bare_snapshot_checks_digest_and_preserves_file_order(tmp_path: Path) -> None:
    path = tmp_path / "snapshot.json"
    data = source().model_dump(mode="json")
    write_json(path, data)
    loaded = load_action_series(path)
    assert loaded.interval() == SeriesSlice(0, 6)
    assert loaded.source.actions == ("0", "1") * 3
    with pytest.raises(ValueError, match="no named partitions"):
        loaded.interval(Partition.TRAIN)
    data["actions"] = list(reversed(loaded.source.actions))
    write_json(path, data)
    with pytest.raises(ValueError, match="digest"):
        load_action_series(path)


def test_experiment_projection_checks_partitions_and_catalogue(tmp_path: Path) -> None:
    path = tmp_path / "experiment.json"
    boundaries = {
        "train": {"start": 0, "stop": 2},
        "validation": {"start": 2, "stop": 4},
        "test": {"start": 5, "stop": 6},
    }
    payload: dict[str, object] = {
        "kind": "dataset",
        "learner": {"kind": "ignored-when-playing"},
        "source": source().model_dump(mode="json"),
        "partitions": boundaries,
    }
    write_json(path, payload)
    assert load_action_series(path).interval(Partition.TEST) == SeriesSlice(5, 6)
    write_json(path, payload | {"actions": ["1", "0"]})
    with pytest.raises(ValueError, match="catalogue"):
        load_action_series(path)
    boundaries["test"]["stop"] = 7
    write_json(path, payload)
    with pytest.raises(ValueError, match="extent"):
        load_action_series(path)
