"""Restoration cannot erase the backend's declared snapshot type."""

from game_engine.domain.choices import ChoiceId
from policy_support.tabular.contracts.base import LearnerBackend, SnapshotStore
from policy_support.tabular.identities import StateId


def wrong_snapshot(
    backend: LearnerBackend[StateId, ChoiceId, tuple[float, ...]],
) -> None:
    backend.restore(("invalid",))
    _crossed: SnapshotStore[tuple[str, ...]] = backend
