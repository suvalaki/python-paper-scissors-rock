"""All supported manifest behaviors have explicit concrete settings types."""

from typing import Annotated

from pydantic import Field

from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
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
from rock_paper_scissors.library.manifest_settings.win_stay_lose_counter import (
    ManifestWinStayLoseCounterSettings,
)
from rock_paper_scissors.library.manifest_settings.windowed_frequency import (
    ManifestWindowedFrequencySettings,
)

type ManifestPolicySettings = Annotated[
    ManifestFixedSettings
    | ManifestPpoSettings
    | ManifestDqnSettings
    | ManifestRandomSettings
    | ManifestMirrorLastSettings
    | ManifestCounterLastSettings
    | ManifestWinStayLoseCounterSettings
    | ManifestImitateWinnerSettings
    | ManifestCumulativeFrequencySettings
    | ManifestWindowedFrequencySettings
    | ManifestRecencyWeightedSettings
    | ManifestOutcomeConditionedSettings
    | ManifestTransitionResponseSettings
    | ManifestContextMatchingSettings
    | ManifestSarsaSettings
    | ManifestQLearningSettings
    | ManifestFrozenSarsaSettings
    | ManifestFrozenQLearningSettings,
    Field(discriminator="kind"),
]


MANIFEST_SETTINGS_SCHEMAS: tuple[type[InitOnlySettings], ...] = (
    ManifestFixedSettings,
    ManifestPpoSettings,
    ManifestDqnSettings,
    ManifestRandomSettings,
    ManifestMirrorLastSettings,
    ManifestCounterLastSettings,
    ManifestWinStayLoseCounterSettings,
    ManifestImitateWinnerSettings,
    ManifestCumulativeFrequencySettings,
    ManifestWindowedFrequencySettings,
    ManifestRecencyWeightedSettings,
    ManifestOutcomeConditionedSettings,
    ManifestTransitionResponseSettings,
    ManifestContextMatchingSettings,
    ManifestSarsaSettings,
    ManifestQLearningSettings,
    ManifestFrozenSarsaSettings,
    ManifestFrozenQLearningSettings,
)
