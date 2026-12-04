"""Validate malformed third-party outputs and recovery after uncertain progress."""

from collections.abc import Callable
from typing import override

import pytest
import torch
from bridge_tests.support import bridge
from skrl.envs.wrappers.torch.pettingzoo_envs import PettingZooWrapper
from torch import Tensor

from game_engine.domain.players import PlayerPair
from game_pettingzoo.lifecycle import BridgeStatus
from game_skrl.base import StockParallel
from game_skrl.environment import SkrlCollection
from game_skrl.reset import RequestedReset
from policy_support.tabular.identities import StateId

type Outputs = tuple[object, object, object, object, object]


class DelegatingStock(StockParallel):
    def __init__(self, target: StockParallel) -> None:
        self.target = target

    @override
    def reset(self) -> tuple[object, object]:
        return self.target.reset()

    @override
    def step(self, actions: dict[str, Tensor]) -> Outputs:
        return self.target.step(actions)

    @override
    def state(self) -> object:
        return self.target.state()

    @override
    def close(self) -> None:
        self.target.close()


class BrokenStep(DelegatingStock):
    def __init__(self, target: StockParallel, field: int, value: object) -> None:
        super().__init__(target)
        self.field, self.value = field, value

    @override
    def step(self, actions: dict[str, Tensor]) -> Outputs:
        output = list(super().step(actions))
        output[self.field] = self.value
        return output[0], output[1], output[2], output[3], output[4]


class BrokenReset(DelegatingStock):
    @override
    def reset(self) -> tuple[object, object]:
        _, info = super().reset()
        return {
            "first": torch.tensor([[1]], dtype=torch.int32),
            "second": torch.tensor([[0]], dtype=torch.int32),
        }, info


class BrokenState(DelegatingStock):
    @override
    def state(self) -> object:
        return {
            "first": torch.tensor([[1, 0]], dtype=torch.int32),
            "second": torch.tensor([[0, 0]], dtype=torch.int32),
        }


class SkippedStep(DelegatingStock):
    @override
    def step(self, actions: dict[str, Tensor]) -> Outputs:
        obs, info = self.target.reset()
        return obs, {}, {}, {}, info


class DoubleStep(DelegatingStock):
    @override
    def step(self, actions: dict[str, Tensor]) -> Outputs:
        self.target.step(actions)
        return self.target.step(actions)


class InterruptedStep(DelegatingStock):
    def __init__(self, target: StockParallel, error: type[BaseException]) -> None:
        super().__init__(target)
        self.error = error

    @override
    def step(self, actions: dict[str, Tensor]) -> Outputs:
        self.target.step(actions)
        raise self.error()


@pytest.mark.parametrize(
    "field,value",
    [
        (0, None),
        (0, {}),
        (0, {"first": torch.tensor([[0]])}),
        (0, {"first": 0, "second": 0}),
        (
            0,
            {
                "first": torch.tensor([[0]], dtype=torch.int32),
                "second": torch.tensor([[0]], dtype=torch.int32),
            },
        ),
        (
            0,
            {
                "first": torch.tensor([[9999]], dtype=torch.int32),
                "second": torch.tensor([[0]], dtype=torch.int32),
            },
        ),
        (1, {"first": torch.tensor([[float("nan")]]), "second": torch.tensor([[0.0]])}),
        (1, {"first": torch.tensor([[3.0]]), "second": torch.tensor([[-2.0]])}),
        (2, {"first": torch.tensor([[True]]), "second": torch.tensor([[False]])}),
        (3, {"first": torch.tensor([[1]]), "second": torch.tensor([[0]])}),
        (4, {"first": [], "second": {}}),
    ],
)
def test_bad_stock_step_quarantines_committed_progress_without_replay(
    field: int, value: object
) -> None:
    env = bridge()
    resetter = RequestedReset(env)
    real = PettingZooWrapper(resetter)
    adapter = SkrlCollection(env, BrokenStep(real, field, value), resetter)
    adapter.reset()
    with pytest.raises((ValueError, TypeError)):
        adapter.step(PlayerPair(torch.tensor([[0]]), torch.tensor([[1]])))
    assert env.environment.state.completed_rounds == 1
    assert adapter.status is BridgeStatus.FAULTED
    with pytest.raises(RuntimeError):
        adapter.step(PlayerPair(torch.tensor([[0]]), torch.tensor([[1]])))
    assert env.environment.state.completed_rounds == 1
    assert adapter.reset() == PlayerPair(StateId(0), StateId(0))


@pytest.mark.parametrize(
    "factory,operation",
    [
        (BrokenReset, "reset"),
        (BrokenState, "state"),
        (SkippedStep, "step"),
        (DoubleStep, "step"),
    ],
)
def test_other_library_failures_quarantine_until_successful_reset(
    factory: Callable[[StockParallel], DelegatingStock], operation: str
) -> None:
    env = bridge()
    resetter = RequestedReset(env)
    adapter = SkrlCollection(env, factory(PettingZooWrapper(resetter)), resetter)
    if operation != "reset":
        adapter.reset()
    with pytest.raises(ValueError):
        if operation == "reset":
            adapter.reset()
        elif operation == "state":
            adapter.state()
        else:
            adapter.step(PlayerPair(torch.tensor([[0]]), torch.tensor([[1]])))
    assert adapter.status is BridgeStatus.FAULTED
    with pytest.raises(RuntimeError):
        adapter.state()
    adapter.close()


@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit])
def test_process_control_after_commit_preserves_progress_without_replay(
    error: type[BaseException],
) -> None:
    env = bridge()
    resetter = RequestedReset(env)
    adapter = SkrlCollection(
        env, InterruptedStep(PettingZooWrapper(resetter), error), resetter
    )
    adapter.reset()
    with pytest.raises(error):
        adapter.step(PlayerPair(torch.tensor([[0]]), torch.tensor([[1]])))
    assert (
        env.environment.state.completed_rounds == 1
        and adapter.status is BridgeStatus.FAULTED
    )
    adapter.reset()
    assert env.environment.state.completed_rounds == 0
