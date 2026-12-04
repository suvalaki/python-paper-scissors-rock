"""Shared experiment configuration is independent of participant selection."""

from typing import Annotated, Literal, Self

from pydantic import BeforeValidator, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.settings.counts import Count, reject_boolean
from policy_training.settings.learners import LearnerSettings, QLearningLearner

type RewardNumber = Annotated[int | float, BeforeValidator(reject_boolean)]


class ExperimentBase(BaseSettings):
    model_config = SettingsConfigDict(
        extra="forbid",
        frozen=True,
        allow_inf_nan=False,
        env_prefix="POLICY_TRAIN_",
        env_nested_delimiter="__",
    )
    actions: tuple[str, ...]
    rewards: tuple[tuple[RewardNumber, ...], ...]
    tolerance: RewardNumber = 0
    learner: LearnerSettings = Field(default_factory=QLearningLearner)
    rounds: Count = Field(default=100, ge=1)
    seed: Count = Field(default=17, ge=0, le=2**63 - 1)
    position: Literal["first", "second"] = "second"

    def specification(self) -> MatrixSpecification[str]:
        return MatrixSpecification(
            ChoiceCatalogue(self.actions), self.rewards, self.tolerance
        )

    @property
    def player(self) -> PlayerId:
        return PlayerId.FIRST if self.position == "first" else PlayerId.SECOND

    @model_validator(mode="after")
    def validate_game(self) -> Self:
        self.learner.options().space(self.specification().catalogue)
        return self
