"""Exercise the published skrl wrapper, not a substitute tensor implementation."""

from dataclasses import replace
from typing import assert_type

import numpy as np
import pytest
import torch
from bridge_tests.support import CommitFailureEnvironment, TerminalEnvironment, bridge
from skrl import config
from skrl.envs.wrappers.torch.pettingzoo_envs import PettingZooWrapper

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.transitions import Continuing, Terminated
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.environment import MatrixParallel
from game_pettingzoo.lifecycle import BridgeStatus
from game_pettingzoo.players import AGENTS
from game_skrl.assembly import wrap_parallel
from game_skrl.preflight import validate_stock_space
from game_skrl.reset import RequestedReset
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.models import LearningSample
from policy_support.tabular.space import HistorySpace


def actions(first: int = 0, second: int = 1) -> PlayerPair[torch.Tensor]:
    return PlayerPair(
        torch.tensor([[first]], dtype=torch.int64),
        torch.tensor([[second]], dtype=torch.int32),
    )


@pytest.mark.parametrize(
    "environment_type,expected",
    [(None, RoundLimitReached), (TerminalEnvironment, Terminated)],
)
def test_real_stock_wrapper_keeps_final_samples_and_public_state(
    environment_type: type[TerminalEnvironment] | None,
    expected: type[RoundLimitReached] | type[Terminated],
) -> None:
    env = (
        bridge(2)
        if environment_type is None
        else bridge(2, environment_type=environment_type)
    )
    wrapped = wrap_parallel(env)
    assert wrapped.reset(seed=17) == PlayerPair(StateId(0), StateId(0))
    initial = wrapped.state()
    assert initial.dtype is torch.int32 and initial.shape == (1, 2)
    first = wrapped.step(actions())
    assert first.first.state == first.second.state == StateId(0)
    assert first.first.next_state == StateId(2) and first.second.next_state == StateId(
        3
    )
    assert first.first.reward.value == 2 and first.second.reward.value == -2
    if environment_type is None:
        assert isinstance(first.first.boundary, Continuing)
        final = wrapped.step(actions(1, 0))
        assert final.first.next_state == StateId(
            11
        ) and final.second.next_state == StateId(14)
    else:
        final = first
    assert (
        isinstance(final.first.boundary, expected)
        and final.first.boundary is final.second.boundary
    )
    assert not env.agents
    public = wrapped.state()
    assert public.tolist() == [
        [final.first.next_state.index, final.second.next_state.index]
    ]
    with pytest.raises(RuntimeError):
        wrapped.step(actions())
    assert wrapped.reset(seed=17) == PlayerPair(StateId(0), StateId(0))
    assert initial.tolist() == [[0, 0]] and final.first.next_state != StateId(0)
    wrapped.close()
    wrapped.close()
    with pytest.raises(RuntimeError):
        wrapped.reset()


@pytest.mark.parametrize(
    "bad",
    [
        torch.tensor([[0.5]]),
        torch.tensor([[True]]),
        torch.tensor([[2]]),
        torch.tensor([[-1]]),
        torch.tensor([0]),
        torch.tensor([[0, 1]]),
        torch.tensor([[0.0]], dtype=torch.float64),
    ],
)
def test_invalid_tensor_actions_do_not_reach_silent_stock_casts(
    bad: torch.Tensor,
) -> None:
    env = bridge()
    wrapped = wrap_parallel(env)
    wrapped.reset()
    old = env.environment.state
    with pytest.raises(ValueError):
        wrapped.step(PlayerPair(torch.tensor([[0]]), bad))
    assert env.environment.state is old and wrapped.status is BridgeStatus.READY


def test_requested_reset_owns_seed_without_framework_global_mutation() -> None:
    env = bridge()
    wrapped = wrap_parallel(env)
    key = config.torch.key
    wrapped.reset(seed=21)
    draws = [env.action_space(agent).sample() for agent in AGENTS for _ in range(10)]
    wrapped.step(actions())
    wrapped.reset(seed=21)
    assert draws == [
        env.action_space(agent).sample() for agent in AGENTS for _ in range(10)
    ]
    assert config.torch.key == key
    assert env.environment.state.context.seed == 21
    wrapped.reset()
    assert env.environment.state.context.seed is None


def test_uncertain_core_failure_quarantines_collection_until_reset() -> None:
    wrapped = wrap_parallel(bridge(environment_type=CommitFailureEnvironment))
    wrapped.reset()
    with pytest.raises(RuntimeError, match="uncertain"):
        wrapped.step(actions())
    assert wrapped.status is BridgeStatus.FAULTED
    with pytest.raises(RuntimeError):
        wrapped.state()
    with pytest.raises(RuntimeError):
        wrapped.step(actions())
    wrapped.reset()
    assert wrapped.status is BridgeStatus.READY


def test_stock_numeric_limits_are_checked_without_allocating_values() -> None:
    env = bridge()
    spec = env.specification
    # C=1 gives a huge declared domain without a huge action catalogue.
    one = replace(
        spec,
        catalogue=type(spec.catalogue)((spec.catalogue.actions[0],)),
        rewards=((0.0,),),
    )
    limits = TableLimits(2**31 + 1, 2**31 + 1, (2**31 + 1) * 4)
    validate_stock_space(one, HistorySpace(1, 2**31 - 1, limits))
    with pytest.raises(ValueError, match="int32"):
        validate_stock_space(one, HistorySpace(1, 2**31, limits))
    for value in (1e40, 1e-50):
        bad = replace(spec, rewards=((0.0, value), (-value, 0.0)))
        with pytest.raises(ValueError, match="float32"):
            validate_stock_space(bad, env.history_space)


def test_stock_dtype_and_fractional_reward_rounding_are_explicit() -> None:
    env = bridge(1)
    resetter = RequestedReset(env)
    stock = PettingZooWrapper(resetter)
    initial, _ = stock.reset()
    assert all(
        value.dtype is torch.int32 and value.shape == (1, 1)
        for value in initial.values()
    )
    obs, rewards, terminal, cutoff, _ = stock.step(
        {"first": actions().first, "second": actions().second}
    )
    assert all(value.dtype is torch.float32 for value in rewards.values())
    assert all(
        value.dtype is torch.bool for value in (*terminal.values(), *cutoff.values())
    )
    assert int(obs["first"].item()) == 2 and np.isfinite(rewards["first"].item())


def test_fractional_domain_rewards_are_retained_after_stock_rounding_validation() -> (
    None
):
    template = bridge()
    spec = replace(template.specification, rewards=((0.0, 0.1), (-0.1, 0.0)))
    env = MatrixParallel(
        MatrixEnvironment(ZeroSumMatrixRules(spec)), spec, template.history_space, 1
    )
    wrapped = wrap_parallel(env)
    wrapped.reset()
    result = wrapped.step(actions())
    assert result.first.reward.value == 0.1 and result.second.reward.value == -0.1
    assert float(np.float32(0.1)) != result.first.reward.value


@pytest.mark.parametrize("count", [1, 3, 9])
def test_other_catalogue_sizes_and_action_identities(count: int) -> None:
    spec = MatrixSpecification(
        ChoiceCatalogue(tuple(f"move-{i}" for i in range(count))),
        tuple(tuple(0.0 for _ in range(count)) for _ in range(count)),
    )
    space = HistorySpace(count, 1, TableLimits(1000, 10000, 40000))
    env = MatrixParallel(MatrixEnvironment(ZeroSumMatrixRules(spec)), spec, space, 1)
    collection = wrap_parallel(env)
    collection.reset()
    result = collection.step(actions(0, count - 1))
    assert_type(result, PlayerPair[LearningSample[StateId, str]])
    assert (
        result.first.action == "move-0" and result.second.action == f"move-{count - 1}"
    )
    assert result.first.next_state == StateId(count)
    assert result.second.next_state == StateId(1 + (count - 1) * count)


def test_duplicate_collection_ownership_is_rejected_and_external_reset_detected() -> (
    None
):
    env = bridge()
    collection = wrap_parallel(env)
    with pytest.raises(RuntimeError, match="belongs"):
        wrap_parallel(env)
    collection.reset()
    collection.step(actions())
    env.reset()
    unchanged = env.environment.state
    with pytest.raises(RuntimeError, match="outside"):
        collection.step(actions())
    assert (
        collection.status is BridgeStatus.FAULTED and env.environment.state is unchanged
    )
    collection.reset()
    assert collection.step(actions()).first.state == StateId(0)


def test_foreign_core_change_is_detected_by_both_layers() -> None:
    env = bridge()
    collection = wrap_parallel(env)
    collection.reset()
    env.environment.reset(env.environment.state.context)
    with pytest.raises(RuntimeError, match="outside"):
        collection.state()
    with pytest.raises(RuntimeError, match="outside"):
        env.state()
    assert env.status is collection.status is BridgeStatus.FAULTED
