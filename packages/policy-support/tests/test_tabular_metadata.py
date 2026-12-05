"""Metadata identity includes exact rewards, order, perspective and table schema."""

from dataclasses import replace

import pytest

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.transitions import Continuing, Terminated
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.shape import TableShape


def metadata() -> TableMetadata[int]:
    return TableMetadata(
        MatrixSpecification(ChoiceCatalogue((0, 1)), ((0.0, 2.0), (-2.0, 0.0))),
        PlayerId.FIRST,
        TableShape(2, 1, 5, 0, ValuePrecision.FLOAT32),
        ContinuingDiscountedReward(0.9),
    )


def test_compatible_identity_and_exact_mismatch_rejection() -> None:
    original = metadata()
    original.require_compatible(metadata())
    for other in (
        replace(original, player=PlayerId.SECOND),
        replace(
            original,
            specification=replace(
                original.specification, catalogue=ChoiceCatalogue((1, 0))
            ),
        ),
        replace(
            original,
            specification=replace(
                original.specification, rewards=((0.0, 3.0), (-3.0, 0.0))
            ),
        ),
        replace(original, specification=replace(original.specification, tolerance=0.1)),
        replace(
            original, shape=replace(original.shape, precision=ValuePrecision.FLOAT64)
        ),
        replace(original, shape=replace(original.shape, terminal_rows=1)),
        replace(original, shape=TableShape(2, 0, 1, 0, ValuePrecision.FLOAT32)),
        replace(original, objective=ContinuingDiscountedReward(0.8)),
    ):
        with pytest.raises(ValueError, match="incompatible"):
            original.require_compatible(other)
    with pytest.raises(ValueError, match="catalogue"):
        replace(original, shape=TableShape(1, 1, 2, 0, ValuePrecision.FLOAT32))


def test_large_integer_rewards_are_compared_without_float_rounding() -> None:
    original = metadata()
    reward = 2**54
    left = replace(
        original,
        specification=replace(
            original.specification, rewards=((0, reward), (-reward, 0))
        ),
    )
    right = replace(
        original,
        specification=replace(
            original.specification, rewards=((0, reward + 1), (-reward - 1, 0))
        ),
    )
    with pytest.raises(ValueError, match="incompatible"):
        left.require_compatible(right)


def test_continuing_objective_bootstraps_at_cutoff_but_not_terminal() -> None:
    objective = ContinuingDiscountedReward(0.9)
    assert objective.bootstrap_discount(Continuing()) == 0.9
    assert objective.bootstrap_discount(RoundLimitReached()) == 0.9
    assert objective.bootstrap_discount(Terminated()) == 0.0
    assert ContinuingDiscountedReward(0).bootstrap_discount(Continuing()) == 0
    for invalid in (-0.1, 1.0, 1.1, True, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="discount"):
            ContinuingDiscountedReward(invalid)


def test_metadata_rejects_untyped_player_schema_and_payoff_values() -> None:
    original = metadata()
    for field, value in (
        ("player", "first"),
        ("schema", "unknown"),
        ("payoff", "unknown"),
    ):
        with pytest.raises(TypeError):
            replace(original, **{field: value})
