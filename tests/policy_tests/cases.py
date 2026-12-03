"""The full declared strategy catalogue for contract-wide regression checks."""

from context_matching_policy.builder import ContextMatchingPolicyBuilder
from context_matching_policy.settings import ContextMatchingPolicySettings
from counter_last_policy.builder import CounterLastPolicyBuilder
from counter_last_policy.settings import CounterLastPolicySettings
from cumulative_frequency_policy.builder import CumulativeFrequencyPolicyBuilder
from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from imitate_winner_policy.builder import ImitateWinnerPolicyBuilder
from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from mirror_last_policy.builder import MirrorLastPolicyBuilder
from mirror_last_policy.settings import MirrorLastPolicySettings
from outcome_conditioned_policy.builder import OutcomeConditionedPolicyBuilder
from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from policy_support.builders.base import HistoryPolicyBuilder
from policy_support.settings.base import HistoryPolicySettings
from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from transition_response_policy.builder import TransitionResponsePolicyBuilder
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.builder import WinStayLoseCounterPolicyBuilder
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.builder import WindowedFrequencyPolicyBuilder
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

BUILDERS: tuple[HistoryPolicyBuilder[int], ...] = (
    MirrorLastPolicyBuilder[int](),
    CounterLastPolicyBuilder[int](),
    WinStayLoseCounterPolicyBuilder[int](),
    ImitateWinnerPolicyBuilder[int](),
    CumulativeFrequencyPolicyBuilder[int](),
    WindowedFrequencyPolicyBuilder[int](),
    RecencyWeightedPolicyBuilder[int](),
    OutcomeConditionedPolicyBuilder[int](),
    TransitionResponsePolicyBuilder[int](),
    ContextMatchingPolicyBuilder[int](),
)
SETTINGS: tuple[HistoryPolicySettings[int], ...] = (
    MirrorLastPolicySettings[int](),
    CounterLastPolicySettings[int](),
    WinStayLoseCounterPolicySettings[int](),
    ImitateWinnerPolicySettings[int](),
    CumulativeFrequencyPolicySettings[int](),
    WindowedFrequencyPolicySettings[int](),
    RecencyWeightedPolicySettings[int](),
    OutcomeConditionedPolicySettings[int](),
    TransitionResponsePolicySettings[int](),
    ContextMatchingPolicySettings[int](),
)
