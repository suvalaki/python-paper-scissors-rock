"""Feature selection supports new fields without implicit ordering or silent imputation."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from dataset_support.features import (
    ContextObservation,
    FeatureSchema,
    NumericColumn,
    NumericField,
    TextColumn,
    TextField,
)
from neural_policy_support.numeric import MaskedNumeric, RequiredNumeric
from neural_policy_support.projection import ContextProjection
from neural_policy_support.tokenization import HashTokenizer


def observation() -> ContextObservation:
    times = (datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 1, 2, tzinfo=UTC))
    return ContextObservation(
        FeatureSchema(
            (NumericField("return", "ratio"), NumericField("rate", "percent")),
            (TextField("news"), TextField("filing")),
        ),
        (
            NumericColumn("return", (0.1, -0.2), (True, True)),
            NumericColumn("rate", (0.0, 4.5), (False, True)),
        ),
        (
            TextColumn("news", (("Earlier headline",), ())),
            TextColumn("filing", ((), ("Quarterly filing",))),
        ),
        times,
        times[-1],
    )


def test_numeric_and_text_selection_is_explicit_and_window_padding_is_owned() -> None:
    projection = ContextProjection(
        (RequiredNumeric("return"),),
        ("filing",),
        window=3,
        tokenizer=HashTokenizer(32, 4),
    )
    features = projection.encode(observation())
    assert features.numeric == ((0.0,), (0.1,), (-0.2,))
    assert features.mask == (False, True, True)
    assert features.news[0] == features.news[1] == (0, 0, 0, 0)
    assert features.news[2] == projection.tokenizer.encode(("Quarterly filing",))


def test_missing_numeric_data_requires_an_explicit_strategy() -> None:
    with pytest.raises(ValueError, match="missing"):
        ContextProjection((RequiredNumeric("rate"),), (), window=2).encode(
            observation()
        )
    projection = ContextProjection(
        (MaskedNumeric("rate", fill=-1.0), RequiredNumeric("return")), (), window=2
    )
    assert projection.names == ("rate", "rate.present", "return")
    assert projection.encode(observation()).numeric == (
        (-1.0, 0.0, 0.1),
        (4.5, 1.0, -0.2),
    )


def test_unknown_fields_fail_instead_of_being_silently_dropped() -> None:
    with pytest.raises(ValueError, match="does not provide"):
        ContextProjection((RequiredNumeric("unknown"),), ()).encode(observation())
    with pytest.raises(ValueError, match="does not provide"):
        ContextProjection((RequiredNumeric("return"),), ("unknown",)).encode(
            observation()
        )


def test_unused_extra_fields_preserve_model_compatibility_but_selected_units_do_not() -> (
    None
):
    view = observation()
    projection = ContextProjection((RequiredNumeric("return"),), ("news",))
    extra = FeatureSchema(
        (*view.schema.numeric, NumericField("another_field")), view.schema.text
    )
    changed = FeatureSchema(
        (NumericField("return", "percent"), *view.schema.numeric[1:]), view.schema.text
    )
    assert projection.compatibility_identity(
        view.schema, "prediction"
    ) == projection.compatibility_identity(extra, "prediction")
    assert projection.compatibility_identity(
        view.schema, "prediction"
    ) != projection.compatibility_identity(changed, "prediction")
    assert projection.compatibility_identity(
        view.schema, "prediction"
    ) != projection.compatibility_identity(view.schema, "rps")


def test_future_feature_rows_are_rejected_at_the_typed_boundary() -> None:
    view = observation()
    with pytest.raises(ValueError, match="future"):
        replace(view, decision_at=view.times[0])
