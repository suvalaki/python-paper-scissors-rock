"""A play request has exactly one supported policy-settings value."""

from typing import Annotated, override

from pydantic import Field

from context_matching_policy.settings import ContextMatchingPolicySettings
from counter_last_policy.settings import CounterLastPolicySettings
from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from fixed_policy.settings import FixedPolicySettings
from game_cli.commands.play import PlayCommand as MatrixPlayCommand
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.choices import ChoiceCatalogue
from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from random_policy.settings import RandomPolicySettings
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from rock_paper_scissors.game import Gesture
from rps_dqn_policy.settings import RpsDqnPolicySettings
from rps_ppo_policy.settings import RpsPpoPolicySettings
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_q_learning_policy.settings import RpsQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings
from rps_sarsa_policy.settings import RpsSarsaPolicySettings
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

type OpponentSettings = Annotated[
    RpsFrozenQLearningPolicySettings
    | RpsFrozenSarsaPolicySettings
    | RpsPpoPolicySettings
    | RpsDqnPolicySettings
    | RpsQLearningPolicySettings
    | RpsSarsaPolicySettings
    | RandomPolicySettings[Gesture]
    | FixedPolicySettings[Gesture]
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


class PlayCommand(MatrixPlayCommand[Gesture]):
    opponent: OpponentSettings

    @override
    def build_opponent(
        self, catalogue: ChoiceCatalogue[Gesture], seed: int | None = None
    ) -> ConfiguredOpponent[Gesture]:
        from rock_paper_scissors.opponent import build_opponent

        return build_opponent(self.opponent, catalogue, seed)
