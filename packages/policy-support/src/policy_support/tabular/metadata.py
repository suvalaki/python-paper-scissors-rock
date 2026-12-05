"""Typed compatibility identity; portable artifact formats belong to a later step."""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from game_engine.domain.identities import PlayerId

if TYPE_CHECKING:
    from game_engine.domain.specification import MatrixSpecification
    from policy_support.tabular.objective import ContinuingDiscountedReward
    from policy_support.tabular.shape import TableShape


class EncoderSchema(Enum):
    JOINT_HISTORY_V1 = "joint-history-v1"


class PayoffConvention(Enum):
    FIRST_ROW_SECOND_NEGATED = "first-row-second-negated"


@dataclass(frozen=True, slots=True)
class TableMetadata[ActionT: Hashable]:
    specification: MatrixSpecification[ActionT]
    player: PlayerId
    shape: TableShape
    objective: ContinuingDiscountedReward
    schema: EncoderSchema = EncoderSchema.JOINT_HISTORY_V1
    payoff: PayoffConvention = PayoffConvention.FIRST_ROW_SECOND_NEGATED

    def __post_init__(self) -> None:
        if len(self.specification.catalogue.actions) != self.shape.choice_count:
            raise ValueError("metadata catalogue must match its table shape")
        if not isinstance(self.player, PlayerId):
            raise TypeError("metadata player must be a declared PlayerId")
        if not isinstance(self.schema, EncoderSchema):
            raise TypeError("metadata encoder schema must be declared")
        if not isinstance(self.payoff, PayoffConvention):
            raise TypeError("metadata payoff convention must be declared")

    def require_compatible(self, expected: TableMetadata[ActionT], /) -> None:
        if self != expected:
            raise ValueError("table metadata is incompatible with the requested policy")
