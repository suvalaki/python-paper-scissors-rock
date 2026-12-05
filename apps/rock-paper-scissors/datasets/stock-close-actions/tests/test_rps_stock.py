"""Explicit thresholds and bijective Gesture assignments delegate transforms."""

from decimal import Decimal

import pytest
from dataset_tests.stock_support import FixturePriceSource, fixture_prices
from pydantic import ValidationError

from rock_paper_scissors.game import Gesture
from rps_stock_close_actions.settings import RpsStockCloseActionsSettings
from stock_close_actions.settings import StockCloseActionsSettings


def settings() -> RpsStockCloseActionsSettings:
    prices = fixture_prices((Decimal(100), Decimal(102), Decimal(102), Decimal(100)))
    r = prices.request
    plan = StockCloseActionsSettings(
        record_count=3,
        instrument=r.instrument,
        start_session=r.start_session,
        end_session=r.end_session,
        basis=r.basis,
        as_of=r.as_of,
    )
    return RpsStockCloseActionsSettings(
        plan=plan,
        deadband=Decimal(1),
        down=Gesture.ROCK,
        same=Gesture.PAPER,
        up=Gesture.SCISSORS,
    )


def test_mapping_and_categorical_provenance_are_concrete() -> None:
    source = FixturePriceSource(
        fixture_prices((Decimal(100), Decimal(102), Decimal(102), Decimal(100)))
    )
    records = settings().builder(source).build().history.snapshot()
    assert tuple(record.action for record in records) == (
        Gesture.SCISSORS,
        Gesture.PAPER,
        Gesture.ROCK,
    )
    assert source.calls == 1


def test_required_assignments_and_duplicate_mapping_fail_before_load() -> None:
    with pytest.raises(ValidationError):
        RpsStockCloseActionsSettings.model_validate({"plan": settings().plan})
    source = FixturePriceSource(
        fixture_prices((Decimal(100), Decimal(102), Decimal(102), Decimal(100)))
    )
    broken = settings().model_copy(update={"up": Gesture.ROCK})
    with pytest.raises(ValueError, match="bijectively"):
        broken.builder(source).build()
    assert source.calls == 0
