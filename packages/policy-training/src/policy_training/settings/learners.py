"""Named learner settings reuse each policy's declared options and factory."""

from __future__ import annotations

from collections.abc import Hashable
from typing import TYPE_CHECKING, Annotated

from pydantic import Field

from q_learning_policy.settings import QLearningPolicySettings
from sarsa_policy.settings import SarsaPolicySettings

if TYPE_CHECKING:
    from q_learning_policy.backend import QLearningBackendFactory
    from sarsa_policy.backend import SarsaBackendFactory


class SarsaLearner(SarsaPolicySettings[str]):
    def factory[ActionT: Hashable](self, seed: int) -> SarsaBackendFactory[ActionT]:
        from sarsa_policy.backend import SarsaBackendFactory

        return SarsaBackendFactory(
            self.parameters(), self.seed if self.seed is not None else seed
        )


class QLearningLearner(QLearningPolicySettings[str]):
    def factory[ActionT: Hashable](self, seed: int) -> QLearningBackendFactory[ActionT]:
        from q_learning_policy.backend import QLearningBackendFactory

        return QLearningBackendFactory(
            self.parameters(), self.seed if self.seed is not None else seed
        )


type LearnerSettings = Annotated[
    SarsaLearner | QLearningLearner, Field(discriminator="kind")
]
