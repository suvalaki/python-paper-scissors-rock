"""Providers retain concrete record and provenance relationships."""

from typing import Protocol

from dataset_support.models import DatasetArtifact


class DatasetBuilder[RecordT, ProvenanceT](Protocol):
    def build(self) -> DatasetArtifact[RecordT, ProvenanceT]: ...
