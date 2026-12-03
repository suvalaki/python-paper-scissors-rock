"""Snapshots and bounded reads preserve ordered append-only ownership."""

import pytest

from game_engine.history.memory import InMemoryHistory


def test_append_snapshot_and_tail() -> None:
    store = InMemoryHistory[int]()
    assert store.snapshot() == store.tail(10) == ()
    store.append(1)
    snapshot = store.snapshot()
    store.append(2)
    store.append(3)
    assert snapshot == (1,)
    assert store.snapshot() == (1, 2, 3)
    assert store.tail(2) == (2, 3)
    assert store.tail(99) == (1, 2, 3)
    assert store.tail(0) == ()
    assert InMemoryHistory[int]().snapshot() == ()


@pytest.mark.parametrize("limit", [-1, True])
def test_invalid_window(limit: int) -> None:
    with pytest.raises(ValueError):
        InMemoryHistory[int]().tail(limit)
