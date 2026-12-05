"""Record exact game/reset and declared reconstructible policy recipes."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import ClassVar, Literal

from game_engine.domain.identities import SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.validation import require_count
from policy_trajectories.versions import GenerationVersions


@dataclass(frozen=True, slots=True)
class FactoryRecipe:
    name: str
    version: str
    configuration: str

    def __post_init__(self) -> None:
        if not all(
            value.strip() for value in (self.name, self.version, self.configuration)
        ):
            raise ValueError("policy recipes must be explicit and nonblank")


@dataclass(frozen=True, slots=True)
class TrajectoryProvenance[ActionT: Hashable]:
    specification: MatrixSpecification[ActionT]
    contexts: tuple[SessionContext, ...]
    rounds_per_segment: int
    seed: int
    policies: PlayerPair[FactoryRecipe]
    versions: GenerationVersions
    schema: ClassVar[Literal["matrix-trajectories-v1"]] = "matrix-trajectories-v1"

    def __post_init__(self) -> None:
        require_count(self.rounds_per_segment, minimum=1, name="rounds per segment")
        require_count(self.seed, minimum=0, name="trajectory seed")
        if not isinstance(self.contexts, tuple) or not self.contexts:
            raise ValueError("trajectory contexts must be a nonempty immutable tuple")
        if len({context.session for context in self.contexts}) != len(self.contexts):
            raise ValueError("trajectory sessions must be unique")
        if any(
            context.seed != self.seed + index
            for index, context in enumerate(self.contexts)
        ):
            raise ValueError("context seeds differ from the declared seed plan")
