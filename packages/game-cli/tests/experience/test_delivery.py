"""Committed rounds wait for their own acknowledgement or explicit closure."""

from threading import Event, Thread
from typing import override
from uuid import uuid4

import pytest

from game_cli.game import Record
from game_cli.tui.base import MessageSink
from game_cli.tui.messages import GameMessage, RoundPresented
from game_cli.tui.shell.delivery import AcknowledgedRoundSink
from game_cli.tui.shell.delivery_states import (
    ClosedDelivery,
    PendingDelivery,
    ReadyDelivery,
)
from game_engine.domain.identities import DecisionId, SessionId


class CollectingSink(MessageSink[str]):
    def __init__(self) -> None:
        self.messages: list[GameMessage[str]] = []
        self.posted = Event()

    @override
    def send_game_message(self, message: GameMessage[str], /) -> bool:
        self.messages.append(message)
        self.posted.set()
        return True


def test_matching_acknowledgement_releases_one_pending_round(
    records: tuple[Record[str], ...],
) -> None:
    sink = CollectingSink()
    delivery = AcknowledgedRoundSink(sink)
    decision = records[0].decision
    delivery.bind(decision.session)
    result: list[bool] = []
    done = Event()

    def send() -> None:
        result.append(delivery.send_game_message(RoundPresented(records[0])))
        done.set()

    worker = Thread(target=send, daemon=True)
    worker.start()
    try:
        assert sink.posted.wait(2)
        assert isinstance(delivery.state, PendingDelivery)
        delivery.acknowledge(DecisionId(SessionId(uuid4()), 1))
        assert not done.wait(0.02)
        delivery.acknowledge(decision)
        assert done.wait(2)
        assert result == [True]
        assert isinstance(delivery.state, ReadyDelivery)
    finally:
        delivery.close()
        worker.join(2)
    assert not worker.is_alive()


def test_close_wakes_a_worker_without_an_acknowledgement(
    records: tuple[Record[str], ...],
) -> None:
    sink = CollectingSink()
    delivery = AcknowledgedRoundSink(sink)
    delivery.bind(records[0].decision.session)
    result: list[bool] = []
    worker = Thread(
        target=lambda: result.append(
            delivery.send_game_message(RoundPresented(records[0]))
        ),
        daemon=True,
    )
    worker.start()
    assert sink.posted.wait(2)
    delivery.close()
    worker.join(2)
    assert not worker.is_alive()
    assert result == [False]
    assert isinstance(delivery.state, ClosedDelivery)


def test_delivery_rejects_foreign_rounds_and_rebinding(
    records: tuple[Record[str], ...],
) -> None:
    delivery = AcknowledgedRoundSink(CollectingSink())
    delivery.bind(SessionId(uuid4()))
    with pytest.raises(ValueError, match="bound session"):
        delivery.send_game_message(RoundPresented(records[0]))
    with pytest.raises(ValueError, match="rebound"):
        delivery.bind(records[0].decision.session)
