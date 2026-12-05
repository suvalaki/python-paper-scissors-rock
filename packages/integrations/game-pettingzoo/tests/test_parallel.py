"""Conformance and differential tests of real core and Parallel interactions."""

from dataclasses import replace
from typing import cast
from uuid import uuid4

import numpy as np
import pytest
from bridge_tests.support import (
    CommitFailureEnvironment,
    ResetFailureEnvironment,
    TerminalEnvironment,
    bridge,
)
from pettingzoo.test import parallel_api_test, parallel_seed_test

from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.lifecycle import BridgeStatus
from game_pettingzoo.players import AGENTS, AgentId
from game_pettingzoo.spaces import observation_space
from policy_support.tabular.history import JointHistory, JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.space import HistorySpace


def untrusted_actions(value: object) -> dict[AgentId, np.int64]:
    return cast("dict[AgentId, np.int64]", value)


def test_pettingzoo_conformance_and_seed_contract() -> None:
    env = bridge()
    parallel_api_test(env, num_cycles=30)
    parallel_seed_test(bridge, num_cycles=20)


@pytest.mark.parametrize("history", [0, 1, 2])
def test_direct_core_equivalence_and_player_relative_completed_history(
    history: int,
) -> None:
    env = bridge(history=history)
    core = MatrixEnvironment(ZeroSumMatrixRules(env.specification))
    core.reset(SessionContext(SessionId(uuid4())))
    obs, info = env.reset(seed=17)
    assert obs == dict.fromkeys(AGENTS, 0) and info == {agent: {} for agent in AGENTS}
    stored = env.state()
    own, opponent = [], []
    for turn, (first, second) in enumerate(((0, 1), (1, 0), (1, 1)), 1):
        actions = env.specification.catalogue.actions
        pair = PlayerPair(actions[first], actions[second])
        record = core.step(
            JointAction(DecisionId(core.state.context.session, turn), pair)
        )
        obs, rewards, terminated, truncated, _ = env.step(
            {"first": np.int64(first), "second": np.int64(second)}
        )
        own.append(JointMove(pair.first, pair.second))
        opponent.append(JointMove(pair.second, pair.first))
        left = JointHistory(tuple(own[-history:]) if history else ())
        right = JointHistory(tuple(opponent[-history:]) if history else ())
        assert StateId(int(obs["first"])) == env.encoder.encode(left)
        assert StateId(int(obs["second"])) == env.encoder.encode(right)
        assert rewards == {
            "first": record.players.first.reward.value,
            "second": record.players.second.reward.value,
        }
        assert not any(terminated.values())
        assert all(truncated.values()) == (turn == 3)
        assert env.state_space.contains(env.state())
        for agent in AGENTS:
            assert env.observation_space(agent).contains(obs[agent])
    assert np.array_equal(stored, np.zeros(2, dtype=np.int64))
    assert not env.agents and set(obs) == set(AGENTS)
    final = dict(obs)
    assert env.step({}) == ({}, {}, {}, {}, {})
    with pytest.raises(RuntimeError):
        env.step({"first": np.int64(0), "second": np.int64(0)})
    reset, _ = env.reset()
    assert reset == dict.fromkeys(AGENTS, 0) and final == obs


@pytest.mark.parametrize("limit", [1, 3])
def test_true_terminal_dominates_cutoff_and_preserves_real_final_views(
    limit: int,
) -> None:
    env = bridge(limit, environment_type=TerminalEnvironment)
    env.reset()
    obs, _, terminal, cutoff, _ = env.step(
        {"first": np.int64(0), "second": np.int64(1)}
    )
    assert obs == {"first": 2, "second": 3}
    assert all(terminal.values()) and not any(cutoff.values())
    assert env.status is BridgeStatus.FINISHED and not env.agents


@pytest.mark.parametrize(
    "actions",
    [
        {},
        {"first": 0},
        {"first": 0, "second": 1, "extra": 0},
        {"first": True, "second": 0},
        {"first": 0.5, "second": 0},
        {"first": 0, "second": -1},
        {"first": 0, "second": 2},
        {"first": np.array([0]), "second": 0},
        {"first": np.bool_(False), "second": 0},
    ],
)
def test_bad_joint_actions_are_rejected_without_any_mutation(
    actions: dict[str, object],
) -> None:
    env = bridge()
    env.reset()
    state = env.environment.state
    with pytest.raises(ValueError):
        env.step(untrusted_actions(actions))
    assert env.environment.state is state and env.last_transition is None
    assert env.status is BridgeStatus.READY
    assert np.array_equal(env.state(), np.zeros(2, dtype=np.int64))


def test_lifecycle_and_uncertain_commit_failure_require_explicit_reset() -> None:
    env = bridge(environment_type=CommitFailureEnvironment)
    with pytest.raises(RuntimeError):
        env.step({})
    with pytest.raises(RuntimeError):
        env.state()
    env.reset()
    with pytest.raises(RuntimeError, match="uncertain"):
        env.step({"first": np.int64(0), "second": np.int64(1)})
    assert env.environment.state.completed_rounds == 1
    assert env.status is BridgeStatus.FAULTED and not env.agents
    with pytest.raises(RuntimeError):
        env.step({})
    env.reset()
    assert env.environment.state.completed_rounds == 0
    env.close()
    env.close()
    with pytest.raises(RuntimeError):
        env.reset()
    assert env.render() is None


def test_seed_reproducibility_stable_spaces_and_invalid_reset_does_not_mutate() -> None:
    env = bridge()
    spaces = [env.action_space(agent) for agent in AGENTS]
    env.reset(seed=7, options={"unused": 1})
    first = [[space.sample() for _ in range(12)] for space in spaces]
    env.reset(seed=7)
    assert first == [[space.sample() for _ in range(12)] for space in spaces]
    assert first[0] != first[1]
    for agent, space in zip(AGENTS, spaces, strict=True):
        assert env.action_space(agent) is space
        assert env.observation_space(agent) is env.observation_space(agent)
    old = env.environment.state
    for seed in (-1, True):
        with pytest.raises(ValueError):
            env.reset(seed=seed)
        assert env.environment.state is old and env.status is BridgeStatus.READY


def test_mismatched_specification_and_invalid_limit_rejected() -> None:
    env = bridge()
    env.specification = replace(env.specification, tolerance=0.1)
    with pytest.raises(ValueError, match="specification"):
        env.reset()
    assert env.status is BridgeStatus.FAULTED
    with pytest.raises(ValueError):
        bridge(round_limit=0)


def test_failed_reset_is_quarantined_and_numeric_preflight_is_bounded() -> None:
    env = bridge(environment_type=ResetFailureEnvironment)
    with pytest.raises(RuntimeError, match="during reset"):
        env.reset()
    assert env.status is BridgeStatus.FAULTED and not env.agents
    with pytest.raises(RuntimeError):
        env.step({})
    huge = 2**64
    space = HistorySpace(1, huge, TableLimits(huge + 1, huge + 1, (huge + 1) * 4))
    with pytest.raises(ValueError, match="int64"):
        observation_space(space)
