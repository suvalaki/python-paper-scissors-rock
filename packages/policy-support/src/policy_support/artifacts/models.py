"""Inference exports contain immutable data and reproducible learner identity."""

from collections.abc import Hashable
from dataclasses import dataclass

from policy_support.tabular.data import TableData
from policy_support.tabular.parameters import Algorithm, LearningParameters


@dataclass(frozen=True, slots=True)
class LearnerVersions:
    skrl: str
    torch: str
    backend: str
    support: str

    def __post_init__(self) -> None:
        if not all((self.skrl, self.torch, self.backend, self.support)):
            raise ValueError("all producer versions must be recorded")


@dataclass(frozen=True, slots=True)
class InferenceArtifact[ActionT: Hashable]:
    table: TableData[ActionT]
    algorithm: Algorithm
    parameters: LearningParameters
    versions: LearnerVersions
