"""Committed-round delivery declares acknowledgement and closure capabilities."""

from collections.abc import Hashable
from typing import Protocol

from game_cli.tui.base import MessageSink
from game_engine.domain.identities import DecisionId, SessionId


class RoundAcknowledgements(Protocol):
    def bind(self, session: SessionId) -> None: ...
    def acknowledge(self, decision: DecisionId) -> None: ...
    def close(self) -> None: ...


class AcknowledgedMessageSink[ActionT: Hashable](
    MessageSink[ActionT], RoundAcknowledgements, Protocol
):
    """One channel provides typed messages and session-owned acknowledgements."""
