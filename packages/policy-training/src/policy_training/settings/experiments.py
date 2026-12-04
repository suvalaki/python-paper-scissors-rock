"""Explicit opponent, self-play and dataset schedules have distinct schemas."""

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from policy_training.settings.base import ExperimentBase as ExperimentBase
from policy_training.settings.base import RewardNumber as RewardNumber
from policy_training.settings.dataset import DatasetExperiment as DatasetExperiment
from policy_training.settings.learners import LearnerSettings, SarsaLearner
from policy_training.settings.opponents import OpponentSettings


class OpponentExperiment(ExperimentBase):
    kind: Literal["opponents"] = "opponents"
    opponents: tuple[OpponentSettings, ...]

    @model_validator(mode="after")
    def validate_schedule(self) -> Self:
        if not self.opponents:
            raise ValueError("at least one reconstructible opponent is required")
        for opponent in self.opponents:
            opponent.build(self.specification().catalogue, self.seed)
        return self


class SelfPlayExperiment(ExperimentBase):
    kind: Literal["self-play"] = "self-play"
    peer: LearnerSettings = Field(default_factory=SarsaLearner)

    @model_validator(mode="after")
    def validate_peer(self) -> Self:
        if self.peer.options().space(
            self.specification().catalogue
        ) != self.learner.options().space(self.specification().catalogue):
            raise ValueError(
                "initial self-play requires matching history domains and precision"
            )
        return self


type ExperimentSettings = Annotated[
    OpponentExperiment | SelfPlayExperiment | DatasetExperiment,
    Field(discriminator="kind"),
]
