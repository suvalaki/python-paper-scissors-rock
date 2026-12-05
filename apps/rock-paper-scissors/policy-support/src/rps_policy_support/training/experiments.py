"""Named application experiments remain compatible with generic checkpoint data."""

from typing import Annotated

from pydantic import Field

from rps_policy_support.training.dataset import RpsDatasetExperiment
from rps_policy_support.training.opponents import RpsOpponentExperiment
from rps_policy_support.training.self_play import RpsSelfPlayExperiment

OpponentExperiment = RpsOpponentExperiment
SelfPlayExperiment = RpsSelfPlayExperiment
type ExperimentSettings = Annotated[
    RpsOpponentExperiment | RpsSelfPlayExperiment | RpsDatasetExperiment,
    Field(discriminator="kind"),
]
