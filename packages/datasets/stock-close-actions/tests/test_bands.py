"""Exact threshold endpoints, singleton neutral band and arbitrary finite choices."""

from decimal import Decimal, localcontext

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from stock_close_actions.bands import (
    BoundaryOwner,
    ClassifierIdentity,
    DirectionBand,
    FiveBand,
    Threshold,
)
from stock_close_actions.five_bands import FiveBandClassifier
from stock_close_actions.mapping import BijectiveChoiceMapping
from stock_close_actions.three_bands import ThreeBandClassifier
from stock_close_actions.thresholds import OrderedThresholdClassifier


@pytest.mark.parametrize(
    "delta,band",
    [
        ("-2", DirectionBand.DOWN),
        ("-1.0001", DirectionBand.DOWN),
        ("-1", DirectionBand.SAME),
        ("0", DirectionBand.SAME),
        ("1", DirectionBand.SAME),
        ("1.0001", DirectionBand.UP),
        ("2", DirectionBand.UP),
    ],
)
def test_three_exact_endpoints(delta: str, band: DirectionBand) -> None:
    assert ThreeBandClassifier(Decimal(1)).classify(Decimal(delta)) is band


@pytest.mark.parametrize(
    "delta,band",
    [
        ("-3", FiveBand.VERY_LOW),
        ("-2", FiveBand.LOW),
        ("-1.5", FiveBand.LOW),
        ("-1", FiveBand.SAME),
        ("0", FiveBand.SAME),
        ("1", FiveBand.SAME),
        ("1.5", FiveBand.HIGH),
        ("2", FiveBand.HIGH),
        ("3", FiveBand.VERY_HIGH),
    ],
)
def test_five_exact_endpoints(delta: str, band: FiveBand) -> None:
    assert FiveBandClassifier(Decimal(1), Decimal(2)).classify(Decimal(delta)) is band


def test_zero_deadband_and_ambient_context() -> None:
    classifier = ThreeBandClassifier(Decimal(0))
    assert [
        classifier.classify(Decimal(value)) for value in ("-0.0001", "0", "0.0001")
    ] == list(DirectionBand)
    with localcontext() as context:
        context.prec = 2
        assert ThreeBandClassifier(Decimal("0.123456789")).identity.thresholds[
            0
        ].value == Decimal("-0.123456789")


def test_arbitrary_bands_and_non_index_action_identities() -> None:
    bands = ("very-small", "small", "large", "very-large")
    classifier = OrderedThresholdClassifier(
        ClassifierIdentity(
            bands, tuple(Threshold(Decimal(x), BoundaryOwner.LOWER) for x in (-1, 0, 1))
        )
    )
    catalogue = ChoiceCatalogue((ChoiceId(90), ChoiceId(7), ChoiceId(50), ChoiceId(3)))
    mapping = BijectiveChoiceMapping(
        bands, catalogue, tuple(zip(bands, catalogue.actions, strict=True))
    )
    assert mapping.choice(classifier.classify(Decimal("0.5"))) is catalogue.actions[2]
    assert mapping.pairs == tuple(zip(bands, catalogue.actions, strict=True))


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-1"])
def test_invalid_deadbands(value: str) -> None:
    with pytest.raises(ValueError):
        ThreeBandClassifier(Decimal(value))
    with pytest.raises(ValueError):
        FiveBandClassifier(Decimal(value), Decimal(2))


def test_malformed_band_definitions_and_mappings() -> None:
    for bands, cuts in (
        ((), ()),
        (("a", "a"), (Threshold(Decimal(0), BoundaryOwner.LOWER),)),
        (("a", "b"), ()),
        (
            ("a", "b", "c"),
            (
                Threshold(Decimal(1), BoundaryOwner.LOWER),
                Threshold(Decimal(0), BoundaryOwner.LOWER),
            ),
        ),
        (
            ("a", "b", "c"),
            (
                Threshold(Decimal(0), BoundaryOwner.LOWER),
                Threshold(Decimal(0), BoundaryOwner.LOWER),
            ),
        ),
    ):
        with pytest.raises(ValueError):
            OrderedThresholdClassifier(ClassifierIdentity(bands, cuts))
    with pytest.raises(ValueError):
        FiveBandClassifier(Decimal(1), Decimal(1))
    for pairs in (
        (("a", 1), ("b", 1)),
        (("b", 2), ("a", 1)),
        (("a", 1),),
        (("a", 1), ("b", 3)),
    ):
        with pytest.raises(ValueError):
            BijectiveChoiceMapping(("a", "b"), ChoiceCatalogue((1, 2)), pairs)
