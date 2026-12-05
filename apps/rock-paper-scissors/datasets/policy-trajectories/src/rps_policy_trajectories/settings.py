"""Required application settings, with no implicit policy or seed selection."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from policy_trajectories.settings import PolicyTrajectoriesSettings
from rps_policy_trajectories.builder import RpsPolicyTrajectoriesBuilder
from rps_policy_trajectories.policies import TrajectoryPolicySettings


class RpsPolicyTrajectoriesSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_TRAJECTORIES_",
        env_nested_delimiter="__",
        frozen=True,
        extra="forbid",
    )
    plan: PolicyTrajectoriesSettings
    first: TrajectoryPolicySettings
    second: TrajectoryPolicySettings

    def builder(self) -> RpsPolicyTrajectoriesBuilder:
        return RpsPolicyTrajectoriesBuilder(self.plan, self.first, self.second)
