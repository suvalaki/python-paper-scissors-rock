"""Pydantic declares policy construction subcommands with source-free settings."""

from pydantic import BaseModel, ConfigDict
from pydantic_settings import CliSubCommand, SettingsError

from rock_paper_scissors.library.manifest_settings.context_matching import (
    ManifestContextMatchingSettings,
)
from rock_paper_scissors.library.manifest_settings.counter_last import (
    ManifestCounterLastSettings,
)
from rock_paper_scissors.library.manifest_settings.cumulative_frequency import (
    ManifestCumulativeFrequencySettings,
)
from rock_paper_scissors.library.manifest_settings.dqn import ManifestDqnSettings
from rock_paper_scissors.library.manifest_settings.fixed import ManifestFixedSettings
from rock_paper_scissors.library.manifest_settings.frozen_q_learning import (
    ManifestFrozenQLearningSettings,
)
from rock_paper_scissors.library.manifest_settings.frozen_sarsa import (
    ManifestFrozenSarsaSettings,
)
from rock_paper_scissors.library.manifest_settings.imitate_winner import (
    ManifestImitateWinnerSettings,
)
from rock_paper_scissors.library.manifest_settings.mirror_last import (
    ManifestMirrorLastSettings,
)
from rock_paper_scissors.library.manifest_settings.outcome_conditioned import (
    ManifestOutcomeConditionedSettings,
)
from rock_paper_scissors.library.manifest_settings.ppo import ManifestPpoSettings
from rock_paper_scissors.library.manifest_settings.q_learning import (
    ManifestQLearningSettings,
)
from rock_paper_scissors.library.manifest_settings.random import ManifestRandomSettings
from rock_paper_scissors.library.manifest_settings.recency_weighted import (
    ManifestRecencyWeightedSettings,
)
from rock_paper_scissors.library.manifest_settings.sarsa import ManifestSarsaSettings
from rock_paper_scissors.library.manifest_settings.transition_response import (
    ManifestTransitionResponseSettings,
)
from rock_paper_scissors.library.manifest_settings.union import ManifestPolicySettings
from rock_paper_scissors.library.manifest_settings.win_stay_lose_counter import (
    ManifestWinStayLoseCounterSettings,
)
from rock_paper_scissors.library.manifest_settings.windowed_frequency import (
    ManifestWindowedFrequencySettings,
)


class PolicyArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    fixed: CliSubCommand[ManifestFixedSettings]
    ppo_pretrained: CliSubCommand[ManifestPpoSettings]
    dqn_pretrained: CliSubCommand[ManifestDqnSettings]
    random: CliSubCommand[ManifestRandomSettings]
    mirror_last: CliSubCommand[ManifestMirrorLastSettings]
    counter_last: CliSubCommand[ManifestCounterLastSettings]
    win_stay_lose_counter: CliSubCommand[ManifestWinStayLoseCounterSettings]
    imitate_winner: CliSubCommand[ManifestImitateWinnerSettings]
    cumulative_frequency: CliSubCommand[ManifestCumulativeFrequencySettings]
    windowed_frequency: CliSubCommand[ManifestWindowedFrequencySettings]
    recency_weighted: CliSubCommand[ManifestRecencyWeightedSettings]
    outcome_conditioned: CliSubCommand[ManifestOutcomeConditionedSettings]
    transition_response: CliSubCommand[ManifestTransitionResponseSettings]
    context_matching: CliSubCommand[ManifestContextMatchingSettings]
    sarsa: CliSubCommand[ManifestSarsaSettings]
    q_learning: CliSubCommand[ManifestQLearningSettings]
    frozen_sarsa: CliSubCommand[ManifestFrozenSarsaSettings]
    frozen_q_learning: CliSubCommand[ManifestFrozenQLearningSettings]

    def configuration(self) -> ManifestPolicySettings:
        selected = tuple(
            item
            for item in (
                self.fixed,
                self.ppo_pretrained,
                self.dqn_pretrained,
                self.random,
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
                self.sarsa,
                self.q_learning,
                self.frozen_sarsa,
                self.frozen_q_learning,
            )
            if item is not None
        )
        if len(selected) != 1:
            raise SettingsError("select exactly one policy implementation")
        return selected[0]
