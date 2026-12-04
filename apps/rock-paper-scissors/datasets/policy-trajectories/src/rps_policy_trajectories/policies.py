"""Exclude adaptive learners from the initial reproducible trajectory contract."""

from dataclasses import dataclass
from importlib.metadata import version
from typing import Annotated, override

from pydantic import Field

from context_matching_policy.settings import ContextMatchingPolicySettings
from counter_last_policy.settings import CounterLastPolicySettings
from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.choices import ChoiceCatalogue
from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from policy_support.settings.base import FeedbackPolicySettings
from policy_trajectories.base import ManagedPolicy, TrajectoryPolicyFactory
from policy_trajectories.decision_only import DecisionOnlyPolicy
from policy_trajectories.feedback_only import FeedbackOnlyPolicy
from policy_trajectories.provenance import FactoryRecipe
from random_policy.settings import RandomPolicySettings
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from rps_game_definition.game import Gesture
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

type TrajectoryPolicySettings = Annotated[
    FixedPolicySettings[Gesture]
    | RandomPolicySettings[Gesture]
    | MirrorLastPolicySettings[Gesture]
    | CounterLastPolicySettings[Gesture]
    | WinStayLoseCounterPolicySettings[Gesture]
    | ImitateWinnerPolicySettings[Gesture]
    | CumulativeFrequencyPolicySettings[Gesture]
    | WindowedFrequencyPolicySettings[Gesture]
    | RecencyWeightedPolicySettings[Gesture]
    | OutcomeConditionedPolicySettings[Gesture]
    | TransitionResponsePolicySettings[Gesture]
    | ContextMatchingPolicySettings[Gesture],
    Field(discriminator="kind"),
]


@dataclass(frozen=True, slots=True)
class RpsTrajectoryPolicyFactory(TrajectoryPolicyFactory[Gesture]):
    settings: TrajectoryPolicySettings

    @property
    @override
    def recipe(self) -> FactoryRecipe:
        return FactoryRecipe(
            self.settings.kind,
            version(f"{self.settings.kind}-policy"),
            self.settings.model_dump_json(),
        )

    @override
    def build(
        self, catalogue: ChoiceCatalogue[Gesture], seed: int
    ) -> ManagedPolicy[Gesture]:
        settings = self.settings
        if isinstance(settings, FeedbackPolicySettings):
            return FeedbackOnlyPolicy(settings.build(catalogue, seed))
        return DecisionOnlyPolicy(settings.build(catalogue, seed))
