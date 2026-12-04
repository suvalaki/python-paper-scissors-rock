"""Named application experiments remain compatible with generic checkpoint data."""

from typing import Annotated

from pydantic import Field

from rock_paper_scissors.training.opponents import RpsOpponentExperiment
from rock_paper_scissors.training.self_play import RpsSelfPlayExperiment

OpponentExperiment = RpsOpponentExperiment
SelfPlayExperiment = RpsSelfPlayExperiment
type ExperimentSettings = Annotated[
    RpsOpponentExperiment | RpsSelfPlayExperiment, Field(discriminator="kind")
]
