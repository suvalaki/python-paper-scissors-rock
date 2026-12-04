"""Finite repetition retains non-index action identity and canonical instances."""

from dataclasses import dataclass
from typing import cast

import pytest
from pydantic import ValidationError

from dataset_support.limits import DatasetLimits
from fixed_actions.builder import FixedActionsBuilder
from fixed_actions.settings import FixedActionsSettings
from game_engine.domain.choices import ChoiceCatalogue, ChoiceId


@dataclass(frozen=True, slots=True)
class NamedChoice:
    name: str


@pytest.mark.parametrize("count", [0, 1, 10])
def test_noncontiguous_identity_and_extent(count: int) -> None:
    catalogue = ChoiceCatalogue((ChoiceId(90), ChoiceId(7), ChoiceId(10)))
    result = FixedActionsBuilder(catalogue, ChoiceId(7), count).build()
    records = result.history.snapshot()
    assert len(records) == result.extent.record_count == count
    assert tuple(r.ordinal for r in records) == tuple(range(count))
    assert all(r.action is catalogue.actions[1] for r in records)
    assert result.provenance.catalogue is catalogue
    assert result.provenance.choice is catalogue.actions[1]
    assert result.provenance.schema == "fixed-actions-v1"
    assert result.history.tail(count + 10) == records


def test_dataclass_actions_and_settings_preserve_types() -> None:
    left, right = NamedChoice("left"), NamedChoice("right")
    catalogue = ChoiceCatalogue((right, left))
    settings = FixedActionsSettings[NamedChoice](
        choice=NamedChoice("left"), record_count=2
    )
    result = settings.builder(catalogue).build()
    assert all(r.action is left for r in result.history.snapshot())


@pytest.mark.parametrize("count", [-1, True, 1.0, "1"])
def test_invalid_counts_fail_before_generation(count: object) -> None:
    with pytest.raises(ValueError):
        FixedActionsBuilder(ChoiceCatalogue(("left",)), "left", cast("int", count))


def test_incompatible_choice_and_allocation_guard() -> None:
    catalogue = ChoiceCatalogue(("left", "right"))
    with pytest.raises(ValueError, match="outside"):
        FixedActionsBuilder(catalogue, "other", 0)
    with pytest.raises(ValueError, match="construction limit"):
        FixedActionsBuilder(catalogue, "left", 3, DatasetLimits(2))
    with pytest.raises(ValidationError):
        FixedActionsSettings[str].model_validate(
            {"choice": "left", "record_count": 1, "seed": 9}
        )
