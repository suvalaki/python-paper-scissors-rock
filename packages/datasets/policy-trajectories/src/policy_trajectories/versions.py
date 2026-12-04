"""Generation identity includes the runtime boundary of owned random streams."""

from dataclasses import dataclass
from importlib.metadata import version
from platform import python_implementation, python_version


@dataclass(frozen=True, slots=True)
class GenerationVersions:
    python_implementation: str
    python_version: str
    engine: str
    provider: str


def generation_versions() -> GenerationVersions:
    return GenerationVersions(
        python_implementation(),
        python_version(),
        version("game-engine"),
        version("policy-trajectories"),
    )
