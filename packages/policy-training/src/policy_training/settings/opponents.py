"""Only recorded, reconstructible catalogue opponents support exact resume."""

from dataclasses import dataclass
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
from policy_training.opponents import Opponent, OpponentFactory
from random_policy.settings import RandomPolicySettings
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

type OpponentSettings = Annotated[
    FixedPolicySettings[str]
    | RandomPolicySettings[str]
    | MirrorLastPolicySettings[str]
    | CounterLastPolicySettings[str]
    | WinStayLoseCounterPolicySettings[str]
    | ImitateWinnerPolicySettings[str]
    | CumulativeFrequencyPolicySettings[str]
    | WindowedFrequencyPolicySettings[str]
    | RecencyWeightedPolicySettings[str]
    | OutcomeConditionedPolicySettings[str]
    | TransitionResponsePolicySettings[str]
    | ContextMatchingPolicySettings[str],
    Field(discriminator="kind"),
]


@dataclass(frozen=True, slots=True)
class ConfiguredOpponent(OpponentFactory[str]):
    settings: OpponentSettings

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> Opponent[str]:
        settings = self.settings
        if isinstance(settings, FeedbackPolicySettings):
            policy = settings.build(catalogue, seed)
            return Opponent(policy, (policy,))
        return Opponent(settings.build(catalogue, seed))
