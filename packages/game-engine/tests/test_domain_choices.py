"""Catalogue ordering, identity validity, and immutable containers."""

from dataclasses import FrozenInstanceError
from typing import TYPE_CHECKING, assert_type

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId

if TYPE_CHECKING:
    from game_engine.contracts.observations.base import SupportsActions


@pytest.mark.parametrize("size", [1, 2, 5, 8])
def test_catalogue_preserves_declared_order_and_action_type(size: int) -> None:
    actions = tuple(ChoiceId(index) for index in reversed(range(size)))
    catalogue = ChoiceCatalogue(actions)
    capability: SupportsActions[ChoiceId] = catalogue
    assert_type(capability.actions, tuple[ChoiceId, ...])
    assert capability.actions == actions


@pytest.mark.parametrize("value", [-1, True, 1.5])
def test_choice_identity_rejects_invalid_indices(value: object) -> None:
    with pytest.raises(ValueError, match="choice index"):
        ChoiceId(value)  # ty: ignore[invalid-argument-type]


def test_catalogue_rejects_missing_and_duplicate_actions() -> None:
    with pytest.raises(ValueError, match="empty"):
        ChoiceCatalogue[ChoiceId](())
    with pytest.raises(ValueError, match="unique"):
        ChoiceCatalogue((ChoiceId(1), ChoiceId(1)))


def test_catalogue_does_not_accept_a_mutable_container() -> None:
    with pytest.raises(TypeError, match="immutable tuple"):
        ChoiceCatalogue([ChoiceId(0)])  # ty: ignore[invalid-argument-type]


def test_catalogue_and_identity_are_immutable() -> None:
    identity = ChoiceId(0)
    catalogue = ChoiceCatalogue((identity,))
    with pytest.raises(FrozenInstanceError):
        identity.index = 2  # ty: ignore[invalid-assignment]
    with pytest.raises(FrozenInstanceError):
        catalogue.actions = ()  # ty: ignore[invalid-assignment]
