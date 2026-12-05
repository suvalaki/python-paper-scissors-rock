"""Owned reproducible streams are independent of global RNG state."""

import random
from typing import cast

import pytest

from dataset_support.limits import DatasetLimits
from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from seeded_random_actions.builder import SeededRandomActionsBuilder
from seeded_random_actions.settings import SeededRandomActionsSettings


def test_repeatability_prefix_and_global_rng_isolation() -> None:
    catalogue = ChoiceCatalogue(
        (ChoiceId(99), ChoiceId(7), ChoiceId(3), ChoiceId(15), ChoiceId(2))
    )
    before = random.getstate()
    builder = SeededRandomActionsBuilder(catalogue, 100, seed=42)
    first = builder.build()
    assert random.getstate() == before
    assert builder.build() == first
    prefix = SeededRandomActionsBuilder(catalogue, 10, seed=42).build()
    assert first.history.snapshot()[:10] == prefix.history.snapshot()
    assert set(r.action for r in first.history.snapshot()) == set(catalogue.actions)
    assert first.provenance.catalogue is catalogue
    assert first.provenance.implementation
    assert first.provenance.python_version
    assert first.provenance.schema == "python-random-choice-v1"
    assert first != SeededRandomActionsBuilder(catalogue, 100, seed=43).build()


def test_interleaved_builds_do_not_share_rng() -> None:
    catalogue = ChoiceCatalogue(("left", "right", "middle"))
    builder = SeededRandomActionsBuilder(catalogue, 20, 8)
    expected = builder.build()
    SeededRandomActionsBuilder(catalogue, 50, 99).build()
    assert builder.build() == expected


def test_empty_and_single_choice_series() -> None:
    catalogue = ChoiceCatalogue(("only",))
    assert SeededRandomActionsBuilder(catalogue, 0, 0).build().history.snapshot() == ()
    result = (
        SeededRandomActionsSettings(record_count=4, seed=0).builder(catalogue).build()
    )
    assert tuple(r.action for r in result.history.snapshot()) == ("only",) * 4
    assert tuple(r.ordinal for r in result.history.snapshot()) == (0, 1, 2, 3)


@pytest.mark.parametrize("value", [-1, True, 1.0, "1"])
def test_strict_counts_and_seed(value: object) -> None:
    catalogue = ChoiceCatalogue(("a", "b"))
    with pytest.raises(ValueError):
        SeededRandomActionsBuilder(catalogue, cast("int", value), 0)
    with pytest.raises(ValueError):
        SeededRandomActionsBuilder(catalogue, 0, cast("int", value))


def test_limit_is_checked_without_sampling() -> None:
    with pytest.raises(ValueError, match="construction limit"):
        SeededRandomActionsBuilder(ChoiceCatalogue(("a",)), 3, 1, DatasetLimits(2))
