"""Combined capability specialization does not erase any type relationships."""

from game_engine.domain.choices import ChoiceId
from policy_support.tabular.contracts.base import (
    ActionPreparer,
    LearnerBackend,
    ValueUpdater,
)
from policy_support.tabular.identities import StateId


def wrong_composition(
    backend: LearnerBackend[StateId, ChoiceId, tuple[float, ...]],
) -> None:
    _backend: LearnerBackend[ChoiceId, ChoiceId, tuple[float, ...]] = backend
    _preparer: ActionPreparer[StateId, StateId] = backend
    _updater: ValueUpdater[StateId, StateId] = backend
