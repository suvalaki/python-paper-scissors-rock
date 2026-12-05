"""Worker-only backpressure bounds queued committed rounds for slower views."""

from collections.abc import Hashable
from threading import Condition
from typing import override

from game_cli.tui.base import MessageSink
from game_cli.tui.messages import GameMessage, RoundPresented
from game_cli.tui.shell.delivery_base import AcknowledgedMessageSink
from game_cli.tui.shell.delivery_states import (
    ClosedDelivery,
    DeliveryState,
    PendingDelivery,
    ReadyDelivery,
)
from game_engine.domain.identities import DecisionId, SessionId


class AcknowledgedRoundSink[ActionT: Hashable](AcknowledgedMessageSink[ActionT]):
    def __init__(self, sink: MessageSink[ActionT]) -> None:
        self._sink = sink
        self._condition = Condition()
        self._state: DeliveryState = ReadyDelivery()
        self._session: SessionId | None = None

    @property
    def state(self) -> DeliveryState:
        with self._condition:
            return self._state

    @override
    def bind(self, session: SessionId) -> None:
        with self._condition:
            if self._session is not None and self._session != session:
                raise ValueError("round delivery cannot be rebound to another session")
            self._session = session

    @override
    def send_game_message(self, message: GameMessage[ActionT], /) -> bool:
        if not isinstance(message, RoundPresented):
            return self._sink.send_game_message(message)
        decision = message.record.decision
        with self._condition:
            if decision.session != self._session:
                raise ValueError("round delivery requires the bound session")
            self._condition.wait_for(
                lambda: not isinstance(self._state, PendingDelivery)
            )
            if isinstance(self._state, ClosedDelivery):
                return False
            self._state = PendingDelivery(decision)
        try:
            posted = self._sink.send_game_message(message)
        except BaseException:
            self.close()
            raise
        if not posted:
            self.close()
            return False
        with self._condition:
            self._condition.wait_for(
                lambda: not isinstance(self._state, PendingDelivery)
            )
            return not isinstance(self._state, ClosedDelivery)

    @override
    def acknowledge(self, decision: DecisionId) -> None:
        with self._condition:
            state = self._state
            if isinstance(state, PendingDelivery) and state.decision == decision:
                self._state = ReadyDelivery()
                self._condition.notify_all()

    @override
    def close(self) -> None:
        with self._condition:
            self._state = ClosedDelivery()
            self._condition.notify_all()
