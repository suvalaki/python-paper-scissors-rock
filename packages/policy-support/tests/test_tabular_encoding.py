"""Exhaustive finite histories establish a bijection and correct rolling eviction."""

from dataclasses import replace
from itertools import product
from uuid import UUID

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import RoundCompleted
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointHistory, JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.space import HistorySpace
from policy_support.validation import completed_sample

LIMITS = TableLimits(max_states=100_000, max_entries=400_000, max_bytes=3_200_000)


@pytest.mark.parametrize(
    "choices,window", [(1, 0), (1, 4), (2, 0), (2, 1), (2, 3), (3, 2), (4, 2)]
)
def test_all_short_and_full_histories_are_unique_contiguous_and_reversible(
    choices: int, window: int
) -> None:
    catalogue = ChoiceCatalogue(tuple(range(choices)))
    space = HistorySpace(choices, window, LIMITS)
    encoder = JointHistoryEncoder(catalogue, space)
    joint_moves = tuple(
        JointMove(own, opponent)
        for own in catalogue.actions
        for opponent in catalogue.actions
    )
    identifiers: set[int] = set()
    for length in range(window + 1):
        for moves in product(joint_moves, repeat=length):
            history = JointHistory(moves)
            state = encoder.encode(history)
            assert state.index not in identifiers
            identifiers.add(state.index)
            assert encoder.decode(state) == history
            assert space.length(state) == length
            for move in joint_moves:
                expected = (*moves, move)[-window:] if window else ()
                assert encoder.advance(state, move) == encoder.encode(
                    JointHistory(expected)
                )
    assert identifiers == set(range(encoder.state_count))
    assert encoder.initial == StateId(0)
    assert encoder.decode(encoder.initial) == JointHistory()


def test_catalogue_positions_not_choice_identity_indexes_define_encoding() -> None:
    left, right = ChoiceId(90), ChoiceId(3)
    catalogue = ChoiceCatalogue((left, right))
    encoder = JointHistoryEncoder(catalogue, HistorySpace(2, 2, LIMITS))
    history = JointHistory((JointMove(right, left), JointMove(left, right)))
    assert encoder.encode(history) == StateId(14)  # offset 5 + (2 * 4 + 1)
    assert encoder.decode(StateId(14)) == history
    reordered = JointHistoryEncoder(
        ChoiceCatalogue((right, left)), HistorySpace(2, 2, LIMITS)
    )
    assert reordered.encode(history) == StateId(11)


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_completed_player_views_form_player_relative_joint_histories(
    player: PlayerId,
) -> None:
    catalogue = ChoiceCatalogue(("left", "right"))
    specification = MatrixSpecification(catalogue, ((0.0, 2.0), (-2.0, 0.0)))
    environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
    session = SessionId(UUID(int=1))
    before = environment.reset(SessionContext(session)).for_player(player)
    record = environment.step(
        JointAction(DecisionId(session, 1), PlayerPair("left", "right"))
    )
    sample = completed_sample(
        before,
        RoundCompleted(record.decision, player, record.players.for_player(player)),
    )
    move = JointMove(sample.own, sample.opponent)
    encoder = JointHistoryEncoder(catalogue, HistorySpace(2, 1, LIMITS))
    assert encoder.advance(encoder.initial, move) == StateId(
        2 if player is PlayerId.FIRST else 3
    )
    assert encoder.decode(encoder.advance(encoder.initial, move)) == JointHistory(
        (move,)
    )


def test_invalid_histories_actions_and_reserved_states_are_rejected() -> None:
    catalogue = ChoiceCatalogue(("a", "b"))
    space = HistorySpace(2, 1, LIMITS, terminal=ReservedTerminalRow())
    encoder = JointHistoryEncoder(catalogue, space)
    for history in (
        JointHistory((JointMove("a", "a"), JointMove("a", "a"))),
        JointHistory((JointMove("unknown", "a"),)),
        JointHistory((JointMove("a", "unknown"),)),
    ):
        with pytest.raises(ValueError):
            encoder.encode(history)
    terminal = space.terminal_state
    assert terminal is not None
    for state in (terminal, StateId(space.shape.state_count + 10)):
        with pytest.raises(ValueError, match="nonterminal"):
            encoder.decode(state)
        with pytest.raises(ValueError, match="nonterminal"):
            encoder.advance(state, JointMove("a", "a"))
    with pytest.raises(ValueError, match="catalogue"):
        encoder.advance(encoder.initial, JointMove("a", "invalid"))
    with pytest.raises(ValueError, match="choice count"):
        JointHistoryEncoder(catalogue, HistorySpace(1, 1, LIMITS))
    # H=0 ignores history length but still rejects actions outside its domain.
    memoryless = JointHistoryEncoder(catalogue, HistorySpace(2, 0, LIMITS))
    with pytest.raises(ValueError, match="catalogue"):
        memoryless.advance(memoryless.initial, JointMove("invalid", "a"))


def test_encoder_is_shareable_and_one_segment_cannot_mutate_another() -> None:
    encoder = JointHistoryEncoder(ChoiceCatalogue((0, 1)), HistorySpace(2, 2, LIMITS))
    initial = encoder.initial
    first = encoder.advance(initial, JointMove(0, 1))
    second = encoder.advance(initial, JointMove(1, 0))
    assert first != second
    assert encoder.initial == initial
    assert encoder.advance(initial, JointMove(0, 1)) == first
    assert encoder.decode(initial) == JointHistory()


def test_mutable_history_containers_are_rejected() -> None:
    with pytest.raises(TypeError, match="immutable"):
        replace(JointHistory[int](), moves=[])
