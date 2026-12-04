"""The root settings compose a play command and named opponent commands."""

from typing import override

from pydantic_settings import (
    CliSubCommand,
    SettingsConfigDict,
    SettingsError,
)

from context_matching_policy.settings import ContextMatchingPolicySettings
from counter_last_policy.settings import CounterLastPolicySettings
from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from fixed_policy.settings import FixedPolicySettings
from game_cli.settings import GameSettings as MatrixGameSettings
from game_cli.settings import PlayArguments as MatrixPlayArguments
from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from random_policy.settings import RandomPolicySettings
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_q_learning_policy.settings import RpsQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings
from rps_sarsa_policy.settings import RpsSarsaPolicySettings
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings


class PlayArguments(MatrixPlayArguments[Gesture]):
    """Adapt the existing named CLI subcommands into a single play request."""

    frozen_q_learning: CliSubCommand[RpsFrozenQLearningPolicySettings]
    frozen_sarsa: CliSubCommand[RpsFrozenSarsaPolicySettings]
    q_learning: CliSubCommand[RpsQLearningPolicySettings]
    sarsa: CliSubCommand[RpsSarsaPolicySettings]
    random: CliSubCommand[RandomPolicySettings[Gesture]]
    fixed: CliSubCommand[FixedPolicySettings[Gesture]]
    mirror_last: CliSubCommand[MirrorLastPolicySettings[Gesture]]
    counter_last: CliSubCommand[CounterLastPolicySettings[Gesture]]
    win_stay_lose_counter: CliSubCommand[WinStayLoseCounterPolicySettings[Gesture]]
    imitate_winner: CliSubCommand[ImitateWinnerPolicySettings[Gesture]]
    cumulative_frequency: CliSubCommand[CumulativeFrequencyPolicySettings[Gesture]]
    windowed_frequency: CliSubCommand[WindowedFrequencyPolicySettings[Gesture]]
    recency_weighted: CliSubCommand[RecencyWeightedPolicySettings[Gesture]]
    outcome_conditioned: CliSubCommand[OutcomeConditionedPolicySettings[Gesture]]
    transition_response: CliSubCommand[TransitionResponsePolicySettings[Gesture]]
    context_matching: CliSubCommand[ContextMatchingPolicySettings[Gesture]]

    @override
    def to_command(self) -> PlayCommand:
        opponents = tuple(
            opponent
            for opponent in (
                self.frozen_q_learning,
                self.frozen_sarsa,
                self.q_learning,
                self.sarsa,
                self.random,
                self.fixed,
                self.mirror_last,
                self.counter_last,
                self.win_stay_lose_counter,
                self.imitate_winner,
                self.cumulative_frequency,
                self.windowed_frequency,
                self.recency_weighted,
                self.outcome_conditioned,
                self.transition_response,
                self.context_matching,
            )
            if opponent is not None
        )
        if len(opponents) != 1:
            raise SettingsError("select exactly one opponent")
        return PlayCommand(rounds=self.rounds, seed=self.seed, opponent=opponents[0])


class GameSettings(MatrixGameSettings[Gesture]):
    model_config = SettingsConfigDict(
        frozen=True,
        env_prefix="MATRIX_GAME_",
        env_nested_delimiter="__",
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        cli_prog_name="rock-paper-scissors",
    )

    play: CliSubCommand[PlayArguments]
