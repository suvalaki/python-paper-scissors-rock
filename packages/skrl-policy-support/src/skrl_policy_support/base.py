"""Contracts for the published library lifecycle and algorithm-specific handoff."""

from collections.abc import Hashable
from typing import Protocol

import torch
from torch import Tensor

from game_engine.domain.identities import SessionId
from policy_support.tabular.contracts.base import LearnerBackend
from policy_support.tabular.identities import StateId
from skrl_policy_support.model import TablePolicyModel
from skrl_policy_support.parameters import Algorithm, LearningParameters
from skrl_policy_support.snapshots import BackendSnapshot


class LibraryAgent(Protocol):
    def act(
        self,
        observations: Tensor,
        states: Tensor | None,
        *,
        timestep: int,
        timesteps: int,
    ) -> tuple[object, object]: ...
    def record_transition(
        self,
        *,
        observations: Tensor,
        states: Tensor,
        actions: Tensor,
        rewards: Tensor,
        next_observations: Tensor,
        next_states: Tensor,
        terminated: Tensor,
        truncated: Tensor,
        timestep: int,
        timesteps: int,
    ) -> None: ...
    def post_interaction(self, *, timestep: int, timesteps: int) -> None: ...


def request_action(agent: LibraryAgent, state: int, timestep: int) -> int:
    output, _ = agent.act(
        torch_state(state), None, timestep=timestep, timesteps=timestep + 1
    )
    if (
        not isinstance(output, Tensor)
        or output.dtype != torch.int64
        or output.shape != (1, 1)
        or output.device.type != "cpu"
    ):
        raise ValueError("library act must return one int64 action")
    scalar: object = output.item()
    if type(scalar) is not int:
        raise ValueError("library action must be integral")
    return scalar


def torch_state(state: int) -> Tensor:
    return torch.tensor([[state]], dtype=torch.int64, device="cpu")


class AlgorithmAdapter(Protocol):
    @property
    def identity(self) -> Algorithm: ...
    def create(
        self, model: TablePolicyModel, parameters: LearningParameters, discount: float
    ) -> LibraryAgent: ...
    def following(
        self, agent: LibraryAgent, model: TablePolicyModel, state: int, timestep: int
    ) -> int: ...


class SessionBackend[ActionT: Hashable](
    LearnerBackend[StateId, ActionT, BackendSnapshot[ActionT]], Protocol
):
    def begin(self, session: SessionId) -> None: ...
    def finish(self) -> None: ...
    def quarantine(self) -> None: ...
