"""A published binding always has matching metadata, backend and initial state."""

from collections.abc import Hashable
from dataclasses import dataclass

from policy_support.tabular.contracts.segments import SegmentBackend
from policy_support.tabular.metadata import TableMetadata


@dataclass(frozen=True, slots=True)
class PolicyBinding[ActionT: Hashable, SnapshotT]:
    metadata: TableMetadata[ActionT]
    backend: SegmentBackend[ActionT, SnapshotT]
    initial: SnapshotT
