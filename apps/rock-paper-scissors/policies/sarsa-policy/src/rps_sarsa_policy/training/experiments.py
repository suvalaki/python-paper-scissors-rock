"""Named Sarsa configurations reuse the game schemas and generic trainer."""

from typing import Annotated

from pydantic import Field

from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rps_policy_support.training.dataset import RpsDatasetExperiment as BaseDataset
from rps_policy_support.training.opponents import RpsOpponentExperiment as BaseOpponent
from rps_policy_support.training.self_play import RpsSelfPlayExperiment as BaseSelfPlay


class RpsSarsaOpponentExperiment(BaseOpponent):
    learner: SarsaLearner = Field(default_factory=SarsaLearner)


class RpsSarsaSelfPlayExperiment(BaseSelfPlay):
    learner: SarsaLearner = Field(default_factory=SarsaLearner)
    peer: QLearningLearner = Field(default_factory=QLearningLearner)


class RpsSarsaDatasetExperiment(BaseDataset):
    learner: SarsaLearner = Field(default_factory=SarsaLearner)


type ExperimentSettings = Annotated[
    RpsSarsaOpponentExperiment | RpsSarsaSelfPlayExperiment | RpsSarsaDatasetExperiment,
    Field(discriminator="kind"),
]
