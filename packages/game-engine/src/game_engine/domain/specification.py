"""Immutable specifications for symmetric zero-sum matrix games."""

from collections.abc import Hashable
from dataclasses import dataclass
from math import isclose

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_finite


@dataclass(frozen=True, slots=True)
class MatrixSpecification[ActionT: Hashable]:
    """Rows and columns follow catalogue order; tolerance is absolute."""

    catalogue: ChoiceCatalogue[ActionT]
    rewards: tuple[tuple[float, ...], ...]
    tolerance: float = 0.0

    def __post_init__(self) -> None:
        require_finite(self.tolerance, name="tolerance")
        if self.tolerance < 0:
            raise ValueError("tolerance must be non-negative")
        size = len(self.catalogue.actions)
        if not isinstance(self.rewards, tuple) or len(self.rewards) != size:
            raise ValueError("matrix must have one immutable row per action")
        for row in self.rewards:
            if not isinstance(row, tuple) or len(row) != size:
                raise ValueError("matrix rows must be immutable and square")
            for value in row:
                require_finite(value, name="matrix reward")
        self._validate_symmetry()

    def _validate_symmetry(self) -> None:
        for i, row in enumerate(self.rewards):
            if not isclose(row[i], 0.0, rel_tol=0.0, abs_tol=self.tolerance):
                raise ValueError("matrix diagonal must be zero")
            for j in range(i):
                if not isclose(
                    row[j],
                    -self.rewards[j][i],
                    rel_tol=0.0,
                    abs_tol=self.tolerance,
                ):
                    raise ValueError("swapping actions must reverse the reward")
