"""Providers publish typed extra fields without importing policies or encoding text."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from zoneinfo import ZoneInfo

import pytest

from daily_market_news.models import MarketSession, NewsItem
from dataset_support.features import NumericField, TextField
from market_direction_examples.base import NumericFunction, TextFunction
from market_direction_examples.builder import MarketExamplesBuilder
from market_direction_examples.numeric import DEFAULT_NUMERIC, DEFAULT_TEXT
from stock_close_actions.bands import DirectionBand


def records() -> tuple[MarketSession, ...]:
    return tuple(
        MarketSession(
            date(2024, 1, 2) + timedelta(days=i), value, value, value, value, 100 + i
        )
        for i, value in enumerate((100.0, 102.0, 99.0, 99.0))
    )


def test_context_is_available_without_a_future_target_and_examples_separate_outcomes() -> (
    None
):
    source = MarketExamplesBuilder(records(), "EXAMPLE", window=2)
    context = source.context_at(1)
    example = source.build().history.snapshot()[0]
    assert context == example.observation
    assert example.target is DirectionBand.UP
    assert example.target_at > context.decision_at
    assert example.successor.decision_at == example.target_at
    assert len(context.times) == 1
    assert context.numeric_column("elapsed_days").values == (0.0,)


def test_future_price_and_news_cannot_change_an_earlier_observation() -> None:
    original = records()
    changed = (
        *original[:2],
        replace(original[2], close=300.0, high=300.0),
        *original[3:],
    )
    first = MarketExamplesBuilder(original, "EXAMPLE").build().history.snapshot()[1]
    second = MarketExamplesBuilder(changed, "EXAMPLE").build().history.snapshot()[1]
    assert first.observation == second.observation
    assert first.target != second.target


@dataclass(frozen=True, slots=True)
class ExtendedSession(MarketSession):
    interest_rate: float | None = None
    filing: str = ""


def rate(previous: ExtendedSession, current: ExtendedSession) -> float | None:
    return current.interest_rate


def filing(current: ExtendedSession) -> tuple[str, ...]:
    return (current.filing,) if current.filing else ()


def test_additional_numeric_and_text_fields_preserve_types_and_missingness() -> None:
    source = tuple(
        ExtendedSession(
            row.date,
            row.open,
            row.high,
            row.low,
            row.close,
            row.volume,
            interest_rate=4.5 if i else None,
            filing=f"Report {i}",
        )
        for i, row in enumerate(records())
    )
    builder = MarketExamplesBuilder(
        source,
        "ANOTHER",
        numeric=(
            *DEFAULT_NUMERIC,
            NumericFunction(NumericField("interest_rate", "percent"), rate),
        ),
        text=(*DEFAULT_TEXT, TextFunction(TextField("filing"), filing)),
    )
    context = builder.context_at(2)
    assert context.numeric_column("interest_rate").values == (0.0, 4.5)
    assert context.numeric_column("interest_rate").present == (False, True)
    assert context.text_column("filing").values == (("Report 0",), ("Report 1",))
    assert builder.build().provenance.schema_sha256 == context.schema.identity


def test_provenance_records_the_transform_but_does_not_choose_partitions() -> None:
    original = MarketExamplesBuilder(records(), "EXAMPLE", window=2).build()
    again = MarketExamplesBuilder(records(), "EXAMPLE", window=2).build()
    different = MarketExamplesBuilder(records(), "EXAMPLE", window=3).build()
    assert original == again
    assert original.provenance.source_sha256 == different.provenance.source_sha256
    assert original.provenance.examples_sha256 != different.provenance.examples_sha256
    assert original.extent.record_count == len(records()) - 1


def test_provider_rejects_news_which_was_not_available_at_the_record_cutoff() -> None:
    source = records()
    future = NewsItem(
        source[0].date,
        "Unpublished",
        "https://example.invalid/1",
        ZoneInfo("America/Los_Angeles"),
    )
    with pytest.raises(ValueError, match="available"):
        MarketExamplesBuilder(
            (replace(source[0], news=(future,)), *source[1:]), "EXAMPLE"
        )
