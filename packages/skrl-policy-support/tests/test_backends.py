"""Numerical oracles against actual released skrl agents and handoff semantics."""

from dataclasses import replace
from typing import assert_type

import pytest
import torch
from learner_tests.support import BackendType, backend, session

from game_engine.domain.boundaries import RoundBoundary, RoundLimitReached
from game_engine.domain.identities import DecisionId
from game_engine.domain.rewards import Reward
from game_engine.domain.transitions import Continuing, Terminated
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.data import TableData
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.models import LearningSample
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.lifecycle import BackendStatus
from skrl_policy_support.parameters import LearningParameters
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.sarsa import SarsaBackend
from skrl_policy_support.snapshots import BackendSnapshot


@pytest.mark.parametrize("kind", [SarsaBackend[str], QLearningBackend[str]])
@pytest.mark.parametrize("boundary", [Continuing(), RoundLimitReached(), Terminated()])
def test_hand_calculated_library_updates_and_sampled_sarsa_action(
    kind: BackendType, boundary: RoundBoundary
) -> None:
    learner = backend(kind)
    initial = learner.snapshot()
    values = [list(row) for row in initial.table.values]
    values[0], values[1] = [2.0, 2.0, 2.0], [2.0, 10.0, 30.0]
    learner.restore(
        replace(
            initial,
            table=TableData(
                initial.table.metadata,
                tuple(tuple(row) for row in values),
                initial.table.visits,
            ),
        )
    )
    learner.begin(session())
    prepared = learner.prepare(DecisionId(session(), 1), StateId(0))
    before = learner.model.generator.get_state().clone()
    assert learner.prepare(prepared.decision, prepared.state) is prepared
    assert torch.equal(before, learner.model.generator.get_state())
    learner.learn(
        LearningSample(
            prepared.decision,
            prepared.state,
            prepared.action,
            Reward(4.0),
            StateId(1),
            boundary,
        )
    )
    action_index = learner.metadata.specification.catalogue.actions.index(
        prepared.action
    )
    if isinstance(boundary, Terminated):
        expected = 2.5
        assert torch.equal(before, learner.model.generator.get_state())
    else:
        expected = 0.0
    if not isinstance(boundary, Terminated):
        bootstrap = 30.0
        if isinstance(learner, SarsaBackend):
            assert learner.model.last_action is not None
            bootstrap = [2.0, 10.0, 30.0][learner.model.last_action]
        expected = 2 + 0.25 * (4 + 0.5 * bootstrap - 2)
    assert learner.model.values[0, action_index].item() == pytest.approx(expected)
    if isinstance(boundary, Continuing):
        cached = learner.model.last_action
        random_state = learner.model.generator.get_state().clone()
        following = learner.prepare(DecisionId(session(), 2), StateId(1))
        assert (
            learner.metadata.specification.catalogue.actions.index(following.action)
            == cached
        )
        assert torch.equal(random_state, learner.model.generator.get_state())
    else:
        assert learner.status is BackendStatus.IDLE
    learner.finish()
    snapshot = learner.snapshot()
    assert_type(snapshot, BackendSnapshot[str])
    assert snapshot.updates == 1 and sum(map(sum, snapshot.table.visits)) == 1
    assert not any(snapshot.table.values[-1])


def test_q_and_sarsa_use_distinguishing_targets_under_exploration() -> None:
    results = []
    for kind in (SarsaBackend[str], QLearningBackend[str]):
        learner = backend(kind)
        original = learner.snapshot()
        rows = list(original.table.values)
        rows[1] = (2.0, 30.0, 10.0)
        learner.restore(
            replace(
                original,
                table=TableData(
                    original.table.metadata, tuple(rows), original.table.visits
                ),
            )
        )
        learner.begin(session())
        choice = learner.prepare(DecisionId(session(), 1), StateId(0))
        learner.learn(
            LearningSample(
                choice.decision,
                choice.state,
                choice.action,
                Reward(4.0),
                StateId(1),
                RoundLimitReached(),
            )
        )
        learner.finish()
        results.append(
            learner.snapshot().table.values[0][
                learner.metadata.specification.catalogue.actions.index(choice.action)
            ]
        )
    assert results == [2.25, 4.75]


def test_segments_snapshots_rng_and_global_seed_are_independent() -> None:
    ambient = torch.random.get_rng_state().clone()
    independent, interleaved, other = (
        backend(seed=17),
        backend(seed=17),
        backend(seed=99),
    )
    sequences = [[], []]
    for i in range(1, 12):
        for position, learner in enumerate((independent, interleaved)):
            learner.begin(session(i))
            sequences[position].append(
                learner.prepare(DecisionId(session(i), 1), StateId(0)).action
            )
            learner.finish()
            other.begin(session(100 + i * 2 + position))
            other.prepare(DecisionId(session(100 + i * 2 + position), 1), StateId(0))
            other.finish()
    assert sequences[0] == sequences[1]
    saved = independent.snapshot()
    restored = backend(seed=3)
    restored.restore(saved)
    for learner in (independent, restored):
        learner.begin(session(999))
    assert independent.prepare(
        DecisionId(session(999), 1), StateId(0)
    ) == restored.prepare(DecisionId(session(999), 1), StateId(0))
    assert torch.equal(ambient, torch.random.get_rng_state())


def test_duplicate_out_of_order_feedback_and_active_restore_are_rejected() -> None:
    learner = backend(epsilon=0)
    initial = learner.snapshot()
    learner.begin(session())
    with pytest.raises(RuntimeError):
        learner.snapshot()
    with pytest.raises(RuntimeError):
        learner.restore(initial)
    prepared = learner.prepare(DecisionId(session(), 1), StateId(0))
    sample = LearningSample(
        prepared.decision,
        prepared.state,
        prepared.action,
        Reward(1.0),
        StateId(1),
        Continuing(),
    )
    with pytest.raises(ValueError):
        learner.learn(replace(sample, action="b"))
    learner.learn(sample)
    with pytest.raises(ValueError):
        learner.learn(sample)
    with pytest.raises(ValueError):
        learner.prepare(DecisionId(session(), 2), StateId(0))
    learner.finish()
    with pytest.raises(ValueError):
        learner.begin(session())
    assert learner.snapshot().updates == 1


def test_invalid_restore_is_atomic_and_size_guards_precede_allocation() -> None:
    learner = backend()
    snapshot = learner.snapshot()
    for bad in (
        replace(snapshot, random_state=b"bad"),
        replace(snapshot, parameters=LearningParameters(0.4, 0.1)),
    ):
        with pytest.raises((ValueError, RuntimeError)):
            learner.restore(bad)
        assert learner.snapshot() == snapshot
    small = HistorySpace(3, 1, TableLimits(11, 33, 200), terminal=ReservedTerminalRow())
    with pytest.raises(ValueError, match="visit"):
        SarsaBackend(learner.metadata, small)
    no_terminal = HistorySpace(3, 1, TableLimits(11, 33, 1000))
    with pytest.raises(ValueError, match="terminal"):
        SarsaBackend(learner.metadata, no_terminal)
    for values in ((0, 0.2), (1.1, 0.2), (0.1, -1), (0.1, True)):
        with pytest.raises(ValueError):
            LearningParameters(*values)
