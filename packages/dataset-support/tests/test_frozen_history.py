"""Dataset readers preserve the engine history contract without write capability."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast

import pytest
from dataset_support import FrozenHistory

from game_engine.history.memory import InMemoryHistory

if TYPE_CHECKING:
    from game_engine.contracts.history.base import HistoryReader


@dataclass(frozen=True, slots=True)
class ActionRecord:
    ordinal: int
    action: Literal["left", "right"]


@pytest.mark.parametrize("limit", [0, 1, 2, 3, 20])
def test_reader_matches_engine_history_order_and_tail(limit: int) -> None:
    records = (ActionRecord(0, "left"), ActionRecord(1, "right"))
    reader: HistoryReader[ActionRecord] = FrozenHistory(records)
    reference = InMemoryHistory[ActionRecord]()
    for record in records:
        reference.append(record)

    assert reader.snapshot() == reference.snapshot() == records
    assert reader.tail(limit) == reference.tail(limit)
    assert reader.snapshot() == records


def test_empty_reader_has_no_records() -> None:
    reader = FrozenHistory[ActionRecord](())
    assert reader.snapshot() == ()
    assert reader.tail(0) == ()
    assert reader.tail(10) == ()


@pytest.mark.parametrize("limit", [-1, True, False, 1.5, "1", None])
def test_invalid_untrusted_limits_are_rejected(limit: object) -> None:
    reader = FrozenHistory[ActionRecord](())
    with pytest.raises(ValueError, match="history limit"):
        reader.tail(cast("int", limit))


@pytest.mark.parametrize("records", [[ActionRecord(0, "left")]])
def test_mutable_input_cannot_alias_reader_collection(records: object) -> None:
    with pytest.raises(TypeError, match="immutable tuple"):
        FrozenHistory(cast("tuple[ActionRecord, ...]", records))
