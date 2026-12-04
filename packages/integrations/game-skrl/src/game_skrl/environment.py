"""Validated typed bindings, with stock skrl owning tensor conversion."""

from collections.abc import Hashable
from typing import TYPE_CHECKING, override

import numpy as np
import torch
from torch import Tensor

from game_engine.domain.boundaries import RoundLimitReached, classify_round_boundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Terminated
from game_pettingzoo.environment import MatrixParallel
from game_pettingzoo.lifecycle import BridgeStatus
from game_skrl.base import StockParallel, TensorCollection
from game_skrl.reset import RequestedReset
from game_skrl.validation import flag, index, infos, players, reward, tensor
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample

if TYPE_CHECKING:
    from game_engine.domain.state import MatrixState


class SkrlCollection[ActionT: Hashable](TensorCollection[ActionT]):
    def __init__(
        self,
        environment: MatrixParallel[ActionT],
        stock: StockParallel,
        resetter: RequestedReset[ActionT],
    ) -> None:
        self.environment, self._stock, self._resetter = environment, stock, resetter
        environment.claim_driver(self)
        self.status = BridgeStatus.NEW
        self._confirmed: MatrixState[ActionT] | None = None
        self._states = PlayerPair(StateId(0), StateId(0))

    @override
    def reset(self, seed: int | None = None) -> PlayerPair[StateId]:
        if self.status is BridgeStatus.CLOSED:
            raise RuntimeError("closed collection cannot be reset")
        self._resetter.request(seed)
        self.status = BridgeStatus.FAULTED
        observations, info = self._stock.reset()
        infos(info)
        states = self._observations(observations)
        if states != PlayerPair(StateId(0), StateId(0)):
            raise ValueError("reset observations must be empty history contexts")
        self._states, self.status = states, BridgeStatus.READY
        self._confirmed = self.environment.environment.state
        return states

    @override
    def step(
        self, actions: PlayerPair[Tensor]
    ) -> PlayerPair[LearningSample[StateId, ActionT]]:
        if self.status is not BridgeStatus.READY:
            raise RuntimeError("reset successfully before stepping collection")
        self._require_current()
        count = self.environment.history_space.choice_count
        first = index(actions.first, count=count, dtypes=(torch.int32, torch.int64))
        second = index(actions.second, count=count, dtypes=(torch.int32, torch.int64))
        previous = self.environment.last_transition
        before = self.environment.environment.state
        expected = DecisionId(before.context.session, before.completed_rounds + 1)
        self.status = BridgeStatus.FAULTED
        observations, rewards, endings, cutoffs, info = self._stock.step(
            {"first": actions.first, "second": actions.second}
        )
        infos(info)
        after = self._observations(observations)
        record = self.environment.last_transition
        if record is None or record is previous:
            raise ValueError("stock wrapper did not commit a core transition")
        if record.decision != expected:
            raise ValueError("stock wrapper did not commit exactly the requested round")
        boundary = classify_round_boundary(
            record.ending,
            round_number=record.decision.round_number,
            round_limit=self.environment.round_limit,
        )
        ending, cutoff, payoffs = players(endings), players(cutoffs), players(rewards)
        self._validate_flags(ending, isinstance(boundary, Terminated))
        self._validate_flags(cutoff, isinstance(boundary, RoundLimitReached))
        core = record.players
        values = PlayerPair(reward(payoffs.first), reward(payoffs.second))
        if values.first != float(
            np.float32(core.first.reward.value)
        ) or values.second != float(np.float32(core.second.reward.value)):
            raise ValueError("stock rewards differ from the committed core rewards")
        catalogue = self.environment.specification.catalogue.actions
        if (
            core.first.action != catalogue[first]
            or core.second.action != catalogue[second]
        ):
            raise ValueError(
                "committed actions differ from the selected catalogue indices"
            )
        public = self.environment.state()
        if after != PlayerPair(StateId(int(public[0])), StateId(int(public[1]))):
            raise ValueError("stock observations differ from the final core history")
        result = PlayerPair(
            LearningSample(
                record.decision,
                self._states.first,
                catalogue[first],
                core.first.reward,
                after.first,
                boundary,
            ),
            LearningSample(
                record.decision,
                self._states.second,
                catalogue[second],
                core.second.reward,
                after.second,
                boundary,
            ),
        )
        self._states = after
        self._confirmed = self.environment.environment.state
        self.status = self.environment.status
        return result

    @override
    def state(self) -> Tensor:
        if self.status not in (BridgeStatus.READY, BridgeStatus.FINISHED):
            raise RuntimeError("no confirmed state is available")
        self._require_current()
        self.status = BridgeStatus.FAULTED
        values = players(self._stock.state())
        first = tensor(values.first, dtypes=(torch.int32,), shape=(1, 2))
        second = tensor(values.second, dtypes=(torch.int32,), shape=(1, 2))
        expected = torch.tensor(
            [[self._states.first.index, self._states.second.index]],
            dtype=torch.int32,
            device="cpu",
        )
        if not torch.equal(first, expected) or not torch.equal(second, expected):
            raise ValueError("stock global state differs from completed public history")
        self.status = self.environment.status
        return first

    @override
    def close(self) -> None:
        if self.status is not BridgeStatus.CLOSED:
            self.status = BridgeStatus.CLOSED
            self._stock.close()

    def _observations(self, values: object) -> PlayerPair[StateId]:
        pair = players(values)
        count = self.environment.encoder.state_count
        return PlayerPair(
            StateId(index(pair.first, count=count, dtypes=(torch.int32,))),
            StateId(index(pair.second, count=count, dtypes=(torch.int32,))),
        )

    def _validate_flags(self, pair: PlayerPair[object], expected: bool) -> None:
        if flag(pair.first) != expected or flag(pair.second) != expected:
            raise ValueError("stock boundary flags differ from core facts")

    def _require_current(self) -> None:
        if (
            self.environment.environment.state is not self._confirmed
            or self.environment.status is not self.status
        ):
            self.status = BridgeStatus.FAULTED
            raise RuntimeError("environment changed outside this collection driver")
