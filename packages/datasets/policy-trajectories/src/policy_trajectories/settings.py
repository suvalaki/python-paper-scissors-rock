"""Provider-owned finite segment plan; applications inject typed factories."""

from collections.abc import Hashable
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, CliSuppress, SettingsConfigDict

from dataset_support.limits import DatasetLimits
from dataset_support.settings import Count
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from policy_trajectories.base import TrajectoryPolicyFactory
from policy_trajectories.builder import PolicyTrajectoriesBuilder


class PolicyTrajectoriesSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="POLICY_TRAJECTORIES_",
        env_nested_delimiter="__",
        frozen=True,
        extra="forbid",
    )
    kind: CliSuppress[Literal["policy-trajectories"]] = "policy-trajectories"
    segments: Count = Field(ge=1)
    rounds_per_segment: Count = Field(ge=1)
    seed: Count = Field(ge=0)
    max_records: Count = Field(default=1_000_000, ge=1)

    def builder[ActionT: Hashable](
        self,
        specification: MatrixSpecification[ActionT],
        factories: PlayerPair[TrajectoryPolicyFactory[ActionT]],
    ) -> PolicyTrajectoriesBuilder[ActionT]:
        return PolicyTrajectoriesBuilder(
            specification,
            factories,
            self.segments,
            self.rounds_per_segment,
            self.seed,
            DatasetLimits(self.max_records),
        )
