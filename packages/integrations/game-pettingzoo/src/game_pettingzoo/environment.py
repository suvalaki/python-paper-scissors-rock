"""One joint core step per Parallel API interaction; no policies or match loop."""

from collections.abc import Hashable
from typing import override
from uuid import uuid4

import numpy as np
from gymnasium.spaces import Discrete, Space
from numpy.typing import NDArray
from pettingzoo import ParallelEnv

from game_engine.contracts.environments.base import Environment
from game_engine.domain.boundaries import RoundLimitReached, classify_round_boundary
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Terminated, Transition
from game_engine.domain.validation import require_count
from game_pettingzoo.lifecycle import BridgeStatus
from game_pettingzoo.players import AGENTS, AgentId, agent_dict, player_pair
from game_pettingzoo.spaces import action_index, observation_space, public_space
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointMove
from policy_support.tabular.space import HistorySpace

type Infos = dict[AgentId, dict[str, object]]
type ParallelStep = tuple[
    dict[AgentId, np.int64],
    dict[AgentId, float],
    dict[AgentId, bool],
    dict[AgentId, bool],
    Infos,
]


class MatrixParallel[ActionT: Hashable](ParallelEnv[AgentId, np.int64, np.int64]):
    device = "cpu"
    render_mode = None

    def __init__(
        self,
        environment: Environment[
            MatrixState[ActionT], MatrixObservation[ActionT], ActionT
        ],
        specification: MatrixSpecification[ActionT],
        space: HistorySpace,
        round_limit: int,
    ) -> None:
        require_count(round_limit, minimum=1, name="round limit")
        self.metadata = {"name": "finite_matrix_v0", "render_modes": []}
        self.environment, self.specification, self.history_space = (
            environment,
            specification,
            space,
        )
        self.round_limit = round_limit
        self.encoder = JointHistoryEncoder(specification.catalogue, space)
        self.possible_agents = list(AGENTS)
        self.agents: list[AgentId] = []
        self.observation_spaces = {agent: observation_space(space) for agent in AGENTS}
        self.action_spaces = {agent: Discrete(space.choice_count) for agent in AGENTS}
        self.state_space = public_space(space)
        self.status = BridgeStatus.NEW
        self._driver: object | None = None
        self._confirmed: MatrixState[ActionT] | None = None
        self._states = PlayerPair(self.encoder.initial, self.encoder.initial)
        self.last_transition: Transition[MatrixObservation[ActionT], ActionT] | None = (
            None
        )

    @override
    def observation_space(self, agent: AgentId) -> Space[np.int64]:
        return self.observation_spaces[agent]

    @override
    def action_space(self, agent: AgentId) -> Space[np.int64]:
        return self.action_spaces[agent]

    @override
    def reset(
        self, seed: int | None = None, options: dict[str, object] | None = None
    ) -> tuple[dict[AgentId, np.int64], Infos]:
        if self.status is BridgeStatus.CLOSED:
            raise RuntimeError("closed environments cannot be reset")
        context = SessionContext(SessionId(uuid4()), seed)
        self.status, self.agents = BridgeStatus.FAULTED, []
        views = self.environment.reset(context)
        if (
            views.first.specification != self.specification
            or views.second.specification != self.specification
        ):
            raise ValueError("core environment specification does not match the bridge")
        seeds = np.random.SeedSequence(seed).generate_state(5, dtype=np.uint32)
        for position, agent in enumerate(AGENTS):
            self.action_spaces[agent].seed(int(seeds[position * 2]))
            self.observation_spaces[agent].seed(int(seeds[position * 2 + 1]))
        self.state_space.seed(int(seeds[4]))
        self._states = PlayerPair(self.encoder.initial, self.encoder.initial)
        self.last_transition = None
        self._confirmed = self.environment.state
        self.agents, self.status = list(AGENTS), BridgeStatus.READY
        return self._observations(), self._infos()

    @override
    def step(self, actions: dict[AgentId, np.int64]) -> ParallelStep:
        if self.status is BridgeStatus.FINISHED and not actions:
            return {}, {}, {}, {}, {}
        if self.status is not BridgeStatus.READY:
            raise RuntimeError("reset successfully before stepping this environment")
        self.require_current()
        indices = player_pair(actions)
        first = action_index(indices.first, self.history_space.choice_count)
        second = action_index(indices.second, self.history_space.choice_count)
        choices = PlayerPair(
            self.specification.catalogue.actions[first],
            self.specification.catalogue.actions[second],
        )
        decision = DecisionId(
            self.environment.state.context.session,
            self.environment.state.completed_rounds + 1,
        )
        # Precompute both next views before the atomic core commitment.
        states = PlayerPair(
            self.encoder.advance(
                self._states.first, JointMove(choices.first, choices.second)
            ),
            self.encoder.advance(
                self._states.second, JointMove(choices.second, choices.first)
            ),
        )
        self.status, self.agents = BridgeStatus.FAULTED, []
        record = self.environment.step(JointAction(decision, choices))
        if record.decision != decision:
            raise ValueError("core transition does not identify the requested decision")
        self.last_transition = record
        boundary = classify_round_boundary(
            record.ending,
            round_number=decision.round_number,
            round_limit=self.round_limit,
        )
        rewards = agent_dict(
            PlayerPair(
                float(record.players.first.reward.value),
                float(record.players.second.reward.value),
            )
        )
        self._states = states
        self._confirmed = self.environment.state
        done = isinstance(boundary, (Terminated, RoundLimitReached))
        self.status = BridgeStatus.FINISHED if done else BridgeStatus.READY
        self.agents = [] if done else list(AGENTS)
        return (
            self._observations(),
            rewards,
            dict.fromkeys(AGENTS, isinstance(boundary, Terminated)),
            dict.fromkeys(AGENTS, isinstance(boundary, RoundLimitReached)),
            self._infos(),
        )

    @override
    def state(self) -> NDArray[np.int64]:
        if self.status not in (BridgeStatus.READY, BridgeStatus.FINISHED):
            raise RuntimeError("no confirmed public state is available")
        self.require_current()
        return np.array(
            [self._states.first.index, self._states.second.index], dtype=np.int64
        )

    @override
    def render(self) -> None:
        return None

    @override
    def close(self) -> None:
        self.status, self.agents = BridgeStatus.CLOSED, []

    def _observations(self) -> dict[AgentId, np.int64]:
        return agent_dict(
            PlayerPair(
                np.int64(self._states.first.index), np.int64(self._states.second.index)
            )
        )

    def _infos(self) -> Infos:
        return {agent: {} for agent in AGENTS}

    def claim_driver(self, driver: object) -> None:
        if self._driver is not None and self._driver is not driver:
            raise RuntimeError(
                "this environment already belongs to a collection driver"
            )
        self._driver = driver

    def require_current(self) -> None:
        if self.environment.state is not self._confirmed:
            self.status, self.agents = BridgeStatus.FAULTED, []
            raise RuntimeError("core environment changed outside its collection driver")
