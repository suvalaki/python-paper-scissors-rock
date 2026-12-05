"""Named QLearning configurations reuse the game schemas and generic trainer."""

from typing import Annotated

from pydantic import Field

from policy_training.settings.learners import QLearningLearner, SarsaLearner
from rps_policy_support.training.dataset import RpsDatasetExperiment as BaseDataset
from rps_policy_support.training.opponents import RpsOpponentExperiment as BaseOpponent
from rps_policy_support.training.self_play import RpsSelfPlayExperiment as BaseSelfPlay


class RpsQLearningOpponentExperiment(BaseOpponent):
    learner: QLearningLearner = Field(default_factory=QLearningLearner)


class RpsQLearningSelfPlayExperiment(BaseSelfPlay):
    learner: QLearningLearner = Field(default_factory=QLearningLearner)
    peer: SarsaLearner = Field(default_factory=SarsaLearner)


class RpsQLearningDatasetExperiment(BaseDataset):
    learner: QLearningLearner = Field(default_factory=QLearningLearner)


type ExperimentSettings = Annotated[
    RpsQLearningOpponentExperiment
    | RpsQLearningSelfPlayExperiment
    | RpsQLearningDatasetExperiment,
    Field(discriminator="kind"),
]
