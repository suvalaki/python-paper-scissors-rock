"""Published Q-learning lifecycle; behavior action follows the value update."""

from typing import override

from skrl.agents.torch.base import ExperimentCfg
from skrl.agents.torch.q_learning import Q_LEARNING, Q_LEARNING_CFG

from skrl_policy_support.base import AlgorithmAdapter, LibraryAgent, request_action
from skrl_policy_support.library import PublicAgent
from skrl_policy_support.model import TablePolicyModel
from skrl_policy_support.parameters import Algorithm, LearningParameters


class QLearningAdapter(AlgorithmAdapter):
    @property
    @override
    def identity(self) -> Algorithm:
        return Algorithm.Q_LEARNING

    @override
    def create(
        self, model: TablePolicyModel, parameters: LearningParameters, discount: float
    ) -> LibraryAgent:
        cfg = Q_LEARNING_CFG(
            learning_rate=parameters.learning_rate,
            discount_factor=discount,
            experiment=ExperimentCfg(write_interval=0, checkpoint_interval=0),
        )
        agent = Q_LEARNING(
            models={"policy": model},
            observation_space=model.observation_space,
            action_space=model.action_space,
            device="cpu",
            cfg=cfg,
        )
        agent.init()
        agent.enable_training_mode(True)
        return PublicAgent(agent)

    @override
    def following(
        self, agent: LibraryAgent, model: TablePolicyModel, state: int, timestep: int
    ) -> int:
        return request_action(agent, state, timestep)
