"""Encoder output and rolling input parameters cannot be exchanged."""

from __future__ import annotations

from typing import TYPE_CHECKING

from game_engine.domain.choices import ChoiceId

if TYPE_CHECKING:
    from policy_support.tabular.encoding.base import StateEncoder
    from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
    from policy_support.tabular.history import JointHistory


def wrong_encoder(encoder: JointHistoryEncoder[ChoiceId]) -> None:
    _crossed: StateEncoder[JointHistory[ChoiceId], ChoiceId] = encoder
    encoder.decode(ChoiceId(0))
