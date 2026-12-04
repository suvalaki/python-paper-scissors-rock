"""Named learner settings reuse each policy's declared options and factory."""

from collections.abc import Hashable
from typing import Annotated

from pydantic import Field

from q_learning_policy.backend import QLearningBackendFactory
from q_learning_policy.settings import QLearningPolicySettings
from sarsa_policy.backend import SarsaBackendFactory
from sarsa_policy.settings import SarsaPolicySettings


class SarsaLearner(SarsaPolicySettings[str]):
    def factory[ActionT: Hashable](self, seed: int) -> SarsaBackendFactory[ActionT]:
        return SarsaBackendFactory(
            self.parameters(), self.seed if self.seed is not None else seed
        )


class QLearningLearner(QLearningPolicySettings[str]):
    def factory[ActionT: Hashable](self, seed: int) -> QLearningBackendFactory[ActionT]:
        return QLearningBackendFactory(
            self.parameters(), self.seed if self.seed is not None else seed
        )


type LearnerSettings = Annotated[
    SarsaLearner | QLearningLearner, Field(discriminator="kind")
]
