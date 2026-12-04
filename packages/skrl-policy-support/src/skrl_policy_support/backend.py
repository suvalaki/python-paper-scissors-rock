"""Single-owner typed lifecycle around actual skrl record/update calls."""

from collections.abc import Hashable
from typing import override

import torch

from game_engine.domain.identities import DecisionId, SessionId
from game_engine.domain.transitions import Continuing, Terminated
from policy_support.tabular.data import TableData, numeric_value
from policy_support.tabular.identities import StateId
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.models import LearningSample, PreparedDecision
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.base import (
    AlgorithmAdapter,
    SessionBackend,
    request_action,
    torch_state,
)
from skrl_policy_support.lifecycle import BackendStatus
from skrl_policy_support.model import TablePolicyModel
from skrl_policy_support.parameters import LearningParameters
from skrl_policy_support.snapshots import BackendSnapshot


class SkrlBackend[ActionT: Hashable](SessionBackend[ActionT]):
    def __init__(
        self,
        metadata: TableMetadata[ActionT],
        space: HistorySpace,
        parameters: LearningParameters,
        adapter: AlgorithmAdapter,
        seed: int | None = None,
    ) -> None:
        if metadata.shape != space.shape or space.terminal_state is None:
            raise ValueError(
                "backend needs matching metadata and a reserved terminal row"
            )
        shape = space.shape
        for row in metadata.specification.rewards:
            for value in row:
                numeric_value(value, shape.precision)
        if (
            shape.state_count > 2**31
            or shape.entries * 8 + shape.payload_bytes > space.limits.max_bytes
        ):
            raise ValueError("backend table plus int64 visit counts exceed the limits")
        self.metadata, self.space, self.parameters = metadata, space, parameters
        self.adapter = adapter
        self.model = TablePolicyModel(shape, parameters.epsilon, seed)
        self.agent = adapter.create(self.model, parameters, metadata.objective.discount)
        self._visits = torch.zeros(
            (shape.state_count, shape.choice_count), dtype=torch.int64, device="cpu"
        )
        self.status = BackendStatus.IDLE
        self.updates = 0
        self._session: SessionId | None = None
        self._expected_state = StateId(0)
        self._round = 1
        self._pending: PreparedDecision[StateId, ActionT] | None = None

    @override
    def begin(self, session: SessionId) -> None:
        if self.status is not BackendStatus.IDLE:
            raise RuntimeError("finish or restore the backend before a new segment")
        if session == self._session:
            raise ValueError("a new segment needs a fresh session identity")
        self._session, self._round, self._expected_state = session, 1, StateId(0)
        self._pending, self.status = None, BackendStatus.ACTIVE

    @override
    def prepare(
        self, decision: DecisionId, state: StateId, /
    ) -> PreparedDecision[StateId, ActionT]:
        self._require_decision(decision, state)
        if self._pending is None:
            self.status = BackendStatus.FAULTED
            choice = request_action(self.agent, state.index, self.updates)
            self._pending = self._prepared(decision, state, choice)
            self.status = BackendStatus.ACTIVE
        return self._pending

    @override
    def learn(self, sample: LearningSample[StateId, ActionT], /) -> None:
        self._require_decision(sample.decision, sample.state)
        expected = PreparedDecision(sample.decision, sample.state, sample.action)
        if self._pending != expected:
            raise ValueError("sample must match the prepared action exactly once")
        self.space.length(sample.next_state)
        payoff = numeric_value(sample.reward.value, self.space.precision)
        action = self.metadata.specification.catalogue.actions.index(sample.action)
        if int(self._visits[sample.state.index, action].item()) == 2**63 - 1:
            raise ValueError("visit count would overflow int64")
        next_state = (
            self.space.shape.context_states
            if isinstance(sample.boundary, Terminated)
            else sample.next_state.index
        )
        self.status = BackendStatus.FAULTED
        self._update(sample, action, payoff, next_state)
        self.updates += 1
        self._visits[sample.state.index, action] += 1
        self._round += 1
        self._expected_state, self._pending = sample.next_state, None
        if isinstance(sample.boundary, Continuing):
            selected = self.adapter.following(
                self.agent, self.model, next_state, self.updates
            )
            self._pending = self._prepared(
                DecisionId(sample.decision.session, self._round),
                sample.next_state,
                selected,
            )
            self.status = BackendStatus.ACTIVE
        else:
            self.status = BackendStatus.IDLE

    def _update(
        self,
        sample: LearningSample[StateId, ActionT],
        action: int,
        payoff: float,
        next_state: int,
    ) -> None:
        observation, following = (
            torch_state(sample.state.index),
            torch_state(next_state),
        )
        terminal = isinstance(sample.boundary, Terminated)
        self.agent.record_transition(
            observations=observation,
            states=observation,
            actions=torch_state(action),
            rewards=torch.tensor(
                [[payoff]], dtype=self.model.values.dtype, device="cpu"
            ),
            next_observations=following,
            next_states=following,
            terminated=torch.tensor([[terminal]], device="cpu"),
            truncated=torch.tensor(
                [[not terminal and not isinstance(sample.boundary, Continuing)]],
                device="cpu",
            ),
            timestep=self.updates,
            timesteps=self.updates + 1,
        )
        self.model.last_action, self.model.last_state = None, None
        self.agent.post_interaction(timestep=self.updates, timesteps=self.updates + 1)
        if not torch.isfinite(self.model.values[sample.state.index, action]).item():
            raise ValueError("library update produced a nonfinite table value")

    @override
    def finish(self) -> None:
        if self.status is BackendStatus.ACTIVE:
            self._pending, self.status = None, BackendStatus.IDLE

    @override
    def quarantine(self) -> None:
        self.status = BackendStatus.FAULTED

    @override
    def snapshot(self) -> BackendSnapshot[ActionT]:
        if self.status is not BackendStatus.IDLE:
            raise RuntimeError("snapshot requires a confirmed segment boundary")
        values = tuple(
            tuple(float(cell.item()) for cell in row) for row in self.model.values
        )
        visits = tuple(tuple(int(cell.item()) for cell in row) for row in self._visits)
        return BackendSnapshot(
            TableData(self.metadata, values, visits),
            self.adapter.identity,
            self.parameters,
            self.updates,
            bytes(self.model.generator.get_state().numpy().tobytes()),
        )

    @override
    def restore(self, snapshot: BackendSnapshot[ActionT], /) -> None:
        if self.status is BackendStatus.ACTIVE:
            raise RuntimeError("cannot restore during an active segment")
        self.metadata.require_compatible(snapshot.table.metadata)
        if (
            snapshot.algorithm is not self.adapter.identity
            or snapshot.parameters != self.parameters
        ):
            raise ValueError("snapshot algorithm/parameters differ")
        generator = torch.Generator(device="cpu")
        random_state = torch.frombuffer(
            bytearray(snapshot.random_state), dtype=torch.uint8
        ).clone()
        generator.set_state(random_state)
        values = torch.tensor(
            snapshot.table.values, dtype=self.model.values.dtype, device="cpu"
        )
        visits = torch.tensor(snapshot.table.visits, dtype=torch.int64, device="cpu")
        self.status = BackendStatus.FAULTED
        with torch.no_grad():
            self.model.values.copy_(values)
        self._visits = visits
        self.model.generator.set_state(generator.get_state())
        self.updates = snapshot.updates
        self._session, self._pending, self.status = None, None, BackendStatus.IDLE

    def _require_decision(self, decision: DecisionId, state: StateId) -> None:
        if self.status is not BackendStatus.ACTIVE:
            raise RuntimeError("begin a healthy segment before choosing or learning")
        if (
            self._session is None
            or decision != DecisionId(self._session, self._round)
            or state != self._expected_state
        ):
            raise ValueError("decision/state does not identify the next interaction")

    def _prepared(
        self, decision: DecisionId, state: StateId, action: int
    ) -> PreparedDecision[StateId, ActionT]:
        catalogue = self.metadata.specification.catalogue.actions
        if not 0 <= action < len(catalogue):
            raise ValueError("library selected an action outside the catalogue")
        return PreparedDecision(decision, state, catalogue[action])
