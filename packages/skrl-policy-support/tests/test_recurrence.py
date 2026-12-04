"""Memoryless self-loop targets and exact resumed persistent learner state."""

import pytest
from learner_tests.support import BackendType, backend, session

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.identities import DecisionId
from game_engine.domain.rewards import Reward
from game_engine.domain.transitions import Continuing
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.models import LearningSample
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.backend import SkrlBackend
from skrl_policy_support.parameters import LearningParameters
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.sarsa import SarsaBackend


@pytest.mark.parametrize("kind", [SarsaBackend[str], QLearningBackend[str]])
@pytest.mark.parametrize("discount", [0.0, 0.5])
@pytest.mark.parametrize("precision", list(ValuePrecision))
def test_h0_self_loop_matches_closed_form(
    kind: BackendType, discount: float, precision: ValuePrecision
) -> None:
    template = backend(kind)
    space = HistorySpace(
        3, 0, TableLimits(2, 6, 1000), precision, ReservedTerminalRow()
    )
    metadata = TableMetadata(
        template.metadata.specification,
        template.metadata.player,
        space.shape,
        ContinuingDiscountedReward(discount),
    )
    learner = kind(metadata, space, LearningParameters(0.25, 0), 17)
    learner.begin(session())
    expected = 0.0
    for turn in range(1, 11):
        selected = learner.prepare(DecisionId(session(), turn), StateId(0))
        boundary = RoundLimitReached() if turn == 10 else Continuing()
        learner.learn(
            LearningSample(
                selected.decision,
                selected.state,
                selected.action,
                Reward(2),
                StateId(0),
                boundary,
            )
        )
        expected += 0.25 * (2 + discount * expected - expected)
        assert learner.model.values[0, 0].item() == pytest.approx(expected, abs=1e-6)
    assert learner.snapshot().updates == 10


def segment(learner: SkrlBackend[str], index: int) -> None:
    identity = session(index)
    learner.begin(identity)
    state = StateId(0)
    for turn in range(1, 5):
        prepared = learner.prepare(DecisionId(identity, turn), state)
        following = StateId(turn)
        learner.learn(
            LearningSample(
                prepared.decision,
                state,
                prepared.action,
                Reward(0.1 * turn),
                following,
                RoundLimitReached() if turn == 4 else Continuing(),
            )
        )
        state = following


@pytest.mark.parametrize("kind", [SarsaBackend[str], QLearningBackend[str]])
def test_resumed_library_state_matches_tables_counters_and_future_rng(
    kind: BackendType,
) -> None:
    original = backend(kind, seed=31)
    segment(original, 1)
    snapshot = original.snapshot()
    restored = backend(kind, seed=99)
    restored.restore(snapshot)
    for identity in range(2, 8):
        segment(original, identity)
        segment(restored, identity)
        assert original.snapshot() == restored.snapshot()
