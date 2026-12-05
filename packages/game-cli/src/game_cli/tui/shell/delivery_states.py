"""Delivery retains at most one decision awaiting presentation."""

from dataclasses import dataclass

from game_engine.domain.identities import DecisionId


@dataclass(frozen=True, slots=True)
class ReadyDelivery:
    pass


@dataclass(frozen=True, slots=True)
class PendingDelivery:
    decision: DecisionId


@dataclass(frozen=True, slots=True)
class ClosedDelivery:
    pass


type DeliveryState = ReadyDelivery | PendingDelivery | ClosedDelivery
