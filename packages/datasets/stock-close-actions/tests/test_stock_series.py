"""Prices become one-sided actions with complete source and strategy provenance."""

from dataclasses import replace
from decimal import Decimal, DefaultContext, localcontext

import pytest
from dataset_tests.stock_support import FixturePriceSource, fixture_prices

from dataset_support.limits import DatasetLimits
from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from stock_close_actions.arithmetic import percentage_change
from stock_close_actions.bands import DirectionBand, FiveBand
from stock_close_actions.builder import StockCloseActionsBuilder
from stock_close_actions.five_bands import FiveBandClassifier
from stock_close_actions.mapping import BijectiveChoiceMapping
from stock_close_actions.prices import CloseBasis, DataVintage
from stock_close_actions.three_bands import ThreeBandClassifier


def test_five_band_history_preserves_generic_mapping_and_prices() -> None:
    prices = fixture_prices(tuple(map(Decimal, (100, 97, 96, 96, 97, 101))))
    source = FixturePriceSource(prices)
    catalogue = ChoiceCatalogue(tuple(ChoiceId(n) for n in (90, 7, 50, 3, 9)))
    mapping = BijectiveChoiceMapping(
        tuple(FiveBand),
        catalogue,
        tuple(zip(tuple(FiveBand), catalogue.actions, strict=True)),
    )
    artifact = StockCloseActionsBuilder(
        prices.request, source, FiveBandClassifier(Decimal("0.5"), Decimal(2)), mapping
    ).build()
    records = artifact.history.snapshot()
    assert tuple(record.band for record in records) == tuple(FiveBand)
    assert tuple(record.action for record in records) == catalogue.actions
    assert tuple(record.ordinal for record in records) == (0, 1, 2, 3, 4)
    assert (
        artifact.extent.record_count == 5 and artifact.extent.source_predecessors == 1
    )
    assert artifact.provenance.source is prices
    assert artifact.provenance.mapping == mapping.pairs
    assert artifact.provenance.source.vintage is DataVintage.RETROSPECTIVE
    assert all(record.available_at == record.current.available_at for record in records)
    assert source.calls == 1


def test_limits_and_incompatible_classifier_fail_before_loading() -> None:
    prices = fixture_prices(tuple(map(Decimal, (100, 101, 102, 103))))
    source = FixturePriceSource(prices)
    mapping = BijectiveChoiceMapping(
        tuple(DirectionBand),
        ChoiceCatalogue((10, 20, 30)),
        tuple(zip(tuple(DirectionBand), (10, 20, 30), strict=True)),
    )
    with pytest.raises(ValueError, match="construction limit"):
        StockCloseActionsBuilder(
            prices.request,
            source,
            ThreeBandClassifier(Decimal(0)),
            mapping,
            DatasetLimits(2),
        )
    other = BijectiveChoiceMapping(
        tuple(reversed(tuple(DirectionBand))),
        mapping.catalogue,
        tuple(zip(tuple(reversed(tuple(DirectionBand))), (10, 20, 30), strict=True)),
    )
    with pytest.raises(ValueError, match="classifier bands"):
        StockCloseActionsBuilder(
            prices.request, source, ThreeBandClassifier(Decimal(0)), other
        )
    assert source.calls == 0


def test_source_cannot_change_basis_or_request() -> None:
    prices = fixture_prices((Decimal(100), Decimal(101)))
    source = FixturePriceSource(
        replace(prices, request=replace(prices.request, basis=CloseBasis.ADJUSTED))
    )
    mapping = BijectiveChoiceMapping(
        tuple(DirectionBand),
        ChoiceCatalogue((1, 2, 3)),
        tuple(zip(tuple(DirectionBand), (1, 2, 3), strict=True)),
    )
    with pytest.raises(ValueError, match="different request"):
        StockCloseActionsBuilder(
            prices.request, source, ThreeBandClassifier(Decimal(0)), mapping
        ).build()


def test_decimal_arithmetic_is_independent_of_ambient_context() -> None:
    expected = percentage_change(Decimal(3), Decimal(4))
    with localcontext() as context:
        context.prec = 2
        assert percentage_change(Decimal(3), Decimal(4)) == expected
    assert percentage_change(Decimal(100), Decimal(103)) == Decimal(3)
    with pytest.raises(ValueError, match="arithmetic range"):
        percentage_change(Decimal("1e-999999"), Decimal("1e999999"))


def test_decimal_default_template_cannot_change_the_arithmetic_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(DefaultContext, "Emax", 2)
    monkeypatch.setattr(DefaultContext, "Emin", -2)
    assert percentage_change(Decimal(1000), Decimal(2000)) == Decimal(100)
