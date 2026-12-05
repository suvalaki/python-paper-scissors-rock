"""Framework-independent decision contract for learned discrete policies."""

from typing import Protocol


class Inference[ObservationT, ActionT](Protocol):
    def infer(self, observation: ObservationT, /) -> ActionT:
        """Choose from a permitted observation without mutating learned parameters."""
        ...


class InputEncoder[ObservationT, FeaturesT](Protocol):
    def encode(self, observation: ObservationT, /) -> FeaturesT:
        """Convert a permitted observation using a declared, reproducible input layout."""
        ...
