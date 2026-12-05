"""Reject incompatible feature channels before entering a tensor backend."""

import pytest

from neural_policy_support.observations import FeatureWindow


@pytest.mark.parametrize(
    "view",
    (
        ((), (), ()),
        (((1.0,),), ((0,),), ()),
        (((1.0,), (1.0, 2.0)), ((0,), (0,)), (True, True)),
        (((1.0,),), ((-1,),), (True,)),
        (((float("nan"),),), ((0,),), (True,)),
    ),
)
def test_invalid_windows_are_rejected(
    view: tuple[
        tuple[tuple[float, ...], ...],
        tuple[tuple[int, ...], ...],
        tuple[bool, ...],
    ],
) -> None:
    with pytest.raises(ValueError):
        FeatureWindow(*view)


def test_completed_features_remain_owned_and_immutable() -> None:
    window = FeatureWindow(((1.0, 0.0),), ((2, 0),), (True,))
    assert window.numeric == ((1.0, 0.0),)
    assert window.news == ((2, 0),)
