"""Source digests bind catalogue order, codec, action bytes and declared revision."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast, override

import pytest

from dataset_support import FrozenHistory
from dataset_support.models import ActionPoint
from dataset_support.series.partitions import ChronologicalPartitions, SeriesSlice
from dataset_support.series.settings import ActionSeriesSettings
from dataset_support.series.source import (
    ActionSeries,
    SourceReference,
    UnsupportedHistoricalInputError,
)
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.artifacts.base import ActionCodec
from policy_support.artifacts.text import TextActions
from policy_training.settings.dataset import require_complete_segments

if TYPE_CHECKING:
    from dataset_support.series.base import ActionRecord
    from game_engine.contracts.history.base import HistoryReader


@dataclass(frozen=True)
class IntegerCodec(ActionCodec[int]):
    identity = "fixture-integer-v1"

    @override
    def encode(self, action: int, /) -> str:
        return f"choice:{action}"


def test_non_index_identities_and_explicit_portable_encoding() -> None:
    catalogue = ChoiceCatalogue((90, 7, 50))
    history = FrozenHistory((ActionPoint(0, 7), ActionPoint(1, 90)))
    reference = SourceReference("fixture", "v1")
    series = ActionSeries.from_history(history, catalogue, reference, IntegerCodec())
    assert series.actions == (7, 90)
    settings = ActionSeriesSettings.from_history(
        history, catalogue, reference, IntegerCodec()
    )
    assert settings.actions == ("choice:7", "choice:90")
    assert settings.digest == series.digest == settings.series().digest
    assert settings.model_validate_json(settings.model_dump_json()) == settings


def test_source_identity_changes_and_ordinals_are_validated() -> None:
    catalogue = ChoiceCatalogue(("left", "right"))
    base = ActionSeries(
        catalogue, ("left",), SourceReference("fixture", "v1"), TextActions[str]()
    )
    assert (
        base.digest
        != ActionSeries(catalogue, ("right",), base.source, base.codec).digest
    )
    assert (
        base.digest
        != ActionSeries(
            catalogue, base.actions, SourceReference("fixture", "v2"), base.codec
        ).digest
    )
    assert (
        base.digest
        != ActionSeries(
            ChoiceCatalogue(("right", "left")), base.actions, base.source, base.codec
        ).digest
    )
    for records in (
        (ActionPoint(1, "left"),),
        (ActionPoint(0, "left"), ActionPoint(2, "right")),
    ):
        with pytest.raises(ValueError, match="ordinals"):
            ActionSeries.from_history(
                FrozenHistory(records), catalogue, base.source, base.codec
            )
    with pytest.raises(UnsupportedHistoricalInputError, match="offline"):
        untrusted: object = FrozenHistory((object(),))
        ActionSeries.from_history(
            cast("HistoryReader[ActionRecord[str]]", untrusted),
            catalogue,
            base.source,
            base.codec,
        )
    with pytest.raises(ValueError):
        ActionSeries(catalogue, (), base.source, base.codec)
    with pytest.raises(ValueError, match="catalogue"):
        ActionSeries(catalogue, ("other",), base.source, base.codec)


def test_chronological_splits_allow_gaps_and_reject_overlap() -> None:
    ChronologicalPartitions(
        SeriesSlice(0, 3), SeriesSlice(6, 9), SeriesSlice(12, 15)
    ).require_extent(15)
    with pytest.raises(ValueError, match="disjoint"):
        ChronologicalPartitions(
            SeriesSlice(0, 5), SeriesSlice(4, 8), SeriesSlice(8, 10)
        )
    plan = ChronologicalPartitions(
        SeriesSlice(0, 3), SeriesSlice(3, 6), SeriesSlice(6, 9)
    )
    with pytest.raises(ValueError, match="extent"):
        plan.require_extent(8)
    with pytest.raises(ValueError, match="equal-sized"):
        require_complete_segments(plan, 2)
