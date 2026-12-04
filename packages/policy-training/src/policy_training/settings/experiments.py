"""Explicit opponent schedules and owned self-play have distinct schemas."""

from typing import Annotated, Literal, Self

from pydantic import BeforeValidator, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from game_engine.presets.paper_scissors_rock import STANDARD_GAME
from mirror_last_policy.settings import MirrorLastPolicySettings
from policy_support.settings.counts import Count, reject_boolean
from policy_training.settings.learners import (
    LearnerSettings,
    QLearningLearner,
    SarsaLearner,
)
from policy_training.settings.opponents import OpponentSettings

type RewardNumber = Annotated[int | float, BeforeValidator(reject_boolean)]


class ExperimentBase(BaseSettings):
    model_config = SettingsConfigDict(
        extra="forbid",
        frozen=True,
        allow_inf_nan=False,
        env_prefix="POLICY_TRAIN_",
        env_nested_delimiter="__",
    )
    actions: tuple[str, ...] = tuple(
        action.value for action in STANDARD_GAME.catalogue.actions
    )
    rewards: tuple[tuple[RewardNumber, ...], ...] = STANDARD_GAME.rewards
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


class OpponentExperiment(ExperimentBase):
    kind: Literal["opponents"] = "opponents"
    opponents: tuple[OpponentSettings, ...] = Field(
        default_factory=lambda: (
            FixedPolicySettings[str](choice="rock"),
            MirrorLastPolicySettings[str](),
        )
    )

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
    OpponentExperiment | SelfPlayExperiment, Field(discriminator="kind")
]
