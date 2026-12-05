"""Published SARSA lifecycle and the exact sampled next-action handoff."""

from typing import override

from skrl.agents.torch.base import ExperimentCfg
from skrl.agents.torch.sarsa import SARSA, SARSA_CFG

from skrl_policy_support.base import AlgorithmAdapter, LibraryAgent
from skrl_policy_support.library import PublicAgent
from skrl_policy_support.model import TablePolicyModel
from skrl_policy_support.parameters import Algorithm, LearningParameters


class SarsaAdapter(AlgorithmAdapter):
    @property
    @override
    def identity(self) -> Algorithm:
        return Algorithm.SARSA

    @override
    def create(
        self, model: TablePolicyModel, parameters: LearningParameters, discount: float
    ) -> LibraryAgent:
        cfg = SARSA_CFG(
            learning_rate=parameters.learning_rate,
            discount_factor=discount,
            experiment=ExperimentCfg(write_interval=0, checkpoint_interval=0),
        )
        agent = SARSA(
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
        if model.last_state != state or model.last_action is None:
            raise ValueError("SARSA update did not prepare its next action")
        return model.last_action
