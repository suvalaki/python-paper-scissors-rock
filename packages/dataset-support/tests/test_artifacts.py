"""Finite artifacts and construction guards enforce declared reader extents."""

from typing import cast

import pytest
from pydantic import ValidationError

from dataset_support import FrozenHistory
from dataset_support.limits import DatasetLimits
from dataset_support.models import ActionPoint, DatasetArtifact, HistoryExtent
from dataset_support.settings import FiniteDatasetSettings


def test_artifact_retains_concrete_provenance_and_reader() -> None:
    reader = FrozenHistory((ActionPoint(0, "left"),))
    artifact = DatasetArtifact(reader, HistoryExtent(1, 1), "fixture-v1")
    assert artifact.history is reader
    assert artifact.provenance == "fixture-v1"
    assert artifact.extent.source_predecessors == 0
    with pytest.raises(ValueError, match="record count"):
        DatasetArtifact(reader, HistoryExtent(0, 0), "fixture-v1")


@pytest.mark.parametrize("value", [-1, True, False, 1.2, "1", None])
def test_domain_counts_are_strict(value: object) -> None:
    number = cast("int", value)
    with pytest.raises(ValueError):
        ActionPoint(number, "left")
    with pytest.raises(ValueError):
        HistoryExtent(number, number)
    with pytest.raises(ValueError):
        DatasetLimits(number)
    with pytest.raises(ValueError):
        DatasetLimits().require(number)


def test_extent_and_limit_boundaries() -> None:
    assert HistoryExtent(0, 0, 1).source_predecessors == 1
    with pytest.raises(ValueError, match="complete finite"):
        HistoryExtent(4, 3)
    with pytest.raises(ValueError):
        HistoryExtent(1, 1, -1)
    with pytest.raises(ValueError):
        DatasetLimits(0)
    DatasetLimits(3).require(3)
    DatasetLimits(3).require(0)
    with pytest.raises(ValueError, match="construction limit"):
        DatasetLimits(3).require(4)


@pytest.mark.parametrize("value", [True, False, 1.0, 1.4, "1.0", "bad", -1])
def test_settings_reject_coercion_that_changes_count_meaning(value: object) -> None:
    with pytest.raises(ValidationError):
        FiniteDatasetSettings.model_validate({"record_count": value})


def test_settings_accept_environment_integer_strings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RECORD_COUNT", "3")
    settings = FiniteDatasetSettings()
    assert settings.record_count == 3
    assert settings.limits() == DatasetLimits()
