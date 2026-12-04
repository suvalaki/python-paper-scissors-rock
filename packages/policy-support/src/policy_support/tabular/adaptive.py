"""Generic online policy assembly, preserving the backend's snapshot relationship."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import SessionStarted
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from policy_support.tabular.contracts.segments import (
    BackendFactory,
    SegmentBackend,
)
from policy_support.tabular.identities import StateId
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.models import LearningSample
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.policy_base import TablePolicy
from policy_support.tabular.policy_binding import PolicyBinding
from policy_support.tabular.policy_context import Idle
from policy_support.tabular.space import HistorySpace


class AdaptiveTablePolicy[ActionT: Hashable, SnapshotT](TablePolicy[ActionT]):
    def __init__(
        self,
        catalogue: ChoiceCatalogue[ActionT],
        space: HistorySpace,
        objective: ContinuingDiscountedReward,
        factory: BackendFactory[ActionT, SnapshotT],
    ) -> None:
        super().__init__(catalogue, space, objective)
        self._factory = factory
        self._binding: PolicyBinding[ActionT, SnapshotT] | None = None

    def _bind(
        self, metadata: TableMetadata[ActionT]
    ) -> SegmentBackend[ActionT, SnapshotT]:
        self._validate_metadata(metadata)
        if self._binding is None:
            self._binding = self._fresh_binding(metadata)
        else:
            self._binding.metadata.require_compatible(metadata)
        return self._binding.backend

    def _fresh_binding(
        self, metadata: TableMetadata[ActionT]
    ) -> PolicyBinding[ActionT, SnapshotT]:
        backend = self._factory.create(metadata, self._space)
        return PolicyBinding(metadata, backend, backend.snapshot())

    def _validate_metadata(self, metadata: TableMetadata[ActionT]) -> None:
        if (
            metadata.specification.catalogue != self._catalogue
            or metadata.shape != self._space.shape
            or metadata.objective != self._objective
        ):
            raise ValueError("table does not match the configured policy")

    @override
    def _on_start(
        self,
        metadata: TableMetadata[ActionT],
        event: SessionStarted[MatrixObservation[ActionT]],
    ) -> None:
        backend = self._bind(metadata)
        try:
            backend.begin(event.session)
        except BaseException:
            self._fault()
            raise

    @override
    def _select(self, decision: DecisionId, state: StateId) -> ActionT:
        return self._require_backend().prepare(decision, state).action

    @override
    def _learn(self, sample: LearningSample[StateId, ActionT]) -> None:
        self._require_backend().learn(sample)

    @override
    def _on_finish(self) -> None:
        self._require_backend().finish()

    @override
    def _on_fault(self) -> None:
        if self._binding is not None:
            self._binding.backend.quarantine()

    def snapshot(self) -> SnapshotT:
        self._require_inactive()
        return self._require_backend().snapshot()

    def restore(self, snapshot: SnapshotT) -> None:
        self._require_inactive()
        metadata = self._factory.metadata(snapshot)
        self._validate_metadata(metadata)
        binding = self._binding
        if binding is None:
            binding = self._fresh_binding(metadata)
            binding.backend.restore(snapshot)
            self._binding = binding
        else:
            binding.metadata.require_compatible(metadata)
            binding.backend.restore(snapshot)
        self._phase = Idle()

    def reset_learned(self) -> None:
        self._require_inactive()
        if self._binding is not None:
            self.restore(self._binding.initial)

    def _require_backend(self) -> SegmentBackend[ActionT, SnapshotT]:
        if self._binding is None:
            raise RuntimeError(
                "start a session or restore metadata before accessing values"
            )
        return self._binding.backend
