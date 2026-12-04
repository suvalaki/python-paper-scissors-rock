"""One real backend per player through the existing stock environment bridge."""

import torch
from bridge_tests.support import bridge

from game_engine.domain.identities import DecisionId, PlayerId
from game_engine.domain.players import PlayerPair
from game_skrl.assembly import wrap_parallel
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.identities import StateId
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.sarsa import SarsaBackend


def test_one_driver_two_backends_and_real_final_samples() -> None:
    env = bridge(round_limit=4)
    space = HistorySpace(2, 2, env.history_space.limits, terminal=ReservedTerminalRow())
    first = SarsaBackend(
        TableMetadata(
            env.specification,
            PlayerId.FIRST,
            space.shape,
            ContinuingDiscountedReward(0.9),
        ),
        space,
        seed=17,
    )
    second = QLearningBackend(
        TableMetadata(
            env.specification,
            PlayerId.SECOND,
            space.shape,
            ContinuingDiscountedReward(0.9),
        ),
        space,
        seed=18,
    )
    collection = wrap_parallel(env)
    states = collection.reset(seed=99)
    session = env.environment.state.context.session
    first.begin(session)
    second.begin(session)
    for turn in range(1, 5):
        decision = DecisionId(session, turn)
        a = first.prepare(decision, states.first).action
        b = second.prepare(decision, states.second).action
        choices = env.specification.catalogue.actions
        samples = collection.step(
            PlayerPair(
                torch.tensor([[choices.index(a)]]), torch.tensor([[choices.index(b)]])
            )
        )
        first.learn(samples.first)
        second.learn(samples.second)
        states = PlayerPair(samples.first.next_state, samples.second.next_state)
    assert first.snapshot().updates == second.snapshot().updates == 4
    retained = first.snapshot()
    # A fresh collection segment resets context while learned data persists.
    next_states = collection.reset()
    next_session = env.environment.state.context.session
    first.begin(next_session)
    assert first.prepare(
        DecisionId(next_session, 1), next_states.first
    ).state == StateId(0)
    first.finish()
    assert first.snapshot().table == retained.table
