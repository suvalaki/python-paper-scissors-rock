"""Validate matrix construction and atomic canonical state transitions."""

from math import inf, nan

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.decisions import JointAction
from game_engine.domain.errors import InvalidActionError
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


@pytest.mark.parametrize("size", [1, 2, 3, 4, 9])
def test_arbitrary_catalogues_and_swapped_rewards(size: int) -> None:
    actions = tuple(ChoiceId(i) for i in range(size))
    specification = MatrixSpecification(
        ChoiceCatalogue(actions),
        tuple(tuple(float(i - j) for j in range(size)) for i in range(size)),
    )
    rules = ZeroSumMatrixRules(specification)
    for i, first in enumerate(actions):
        for j, second in enumerate(actions):
            rewards = rules.evaluate(PlayerPair(first, second))
            swapped = rules.evaluate(PlayerPair(second, first))
            assert rewards.first.value == i - j
            assert rewards.first.value == -rewards.second.value
            assert rewards.first == swapped.second


@pytest.mark.parametrize(
    "matrix",
    [
        (),
        ((0.0,),),
        ((0.0, 1.0),),
        ((1.0, 1.0), (-1.0, 0.0)),
        ((0.0, 1.0), (1.0, 0.0)),
        ((0.0, inf), (-inf, 0.0)),
        ((0.0, nan), (nan, 0.0)),
    ],
)
def test_invalid_matrix_is_rejected(matrix: tuple[tuple[float, ...], ...]) -> None:
    with pytest.raises(ValueError):
        MatrixSpecification(ChoiceCatalogue((ChoiceId(0), ChoiceId(1))), matrix)


@pytest.mark.parametrize("tolerance", [-1.0, inf, nan, True])
def test_invalid_tolerance(tolerance: float) -> None:
    with pytest.raises(ValueError):
        MatrixSpecification(ChoiceCatalogue((ChoiceId(0),)), ((0.0,),), tolerance)


def test_float_tolerance_is_explicit_and_absolute() -> None:
    catalogue = ChoiceCatalogue((ChoiceId(0), ChoiceId(1)))
    matrix = ((0.0, 0.1), (-0.10001, 0.0))
    with pytest.raises(ValueError, match="swapping"):
        MatrixSpecification(catalogue, matrix)
    MatrixSpecification(catalogue, matrix, tolerance=0.0001)


def test_wrong_row_width() -> None:
    with pytest.raises(ValueError, match="square"):
        MatrixSpecification(
            ChoiceCatalogue((ChoiceId(0), ChoiceId(1))), ((0.0,), (0.0,))
        )


def test_state_ownership_scores_and_revealed_information(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    environment = MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))
    with pytest.raises(RuntimeError, match="reset"):
        environment.observe(PlayerId.FIRST)
    observations = environment.reset(SessionContext(session_id))
    initial = environment.state
    assert observations.first.state is observations.second.state is initial
    assert observations.first.specification is matrix_specification
    assert observations.first.actions == matrix_specification.catalogue.actions
    assert initial.latest is None
    for number in (1, 2):
        record = environment.step(
            JointAction(
                DecisionId(session_id, number), PlayerPair(ChoiceId(0), ChoiceId(2))
            )
        )
        assert record.players.first.after.state is environment.state
        assert environment.state.completed_rounds == number
        assert environment.state.scores.first.value == number
        assert environment.state.scores.second.value == -number
        assert record.players.first.before.state.completed_rounds == number - 1
        assert record.players.first.after.state.latest is not None
        assert (
            record.players.first.after.state.latest.actions.choices.second
            == ChoiceId(2)
        )
    assert initial.completed_rounds == 0
    assert initial.scores.first.value == 0
    environment.reset(SessionContext(session_id))
    assert environment.state.latest is None
    assert environment.state.scores.first.value == 0


def test_rejected_joint_action_is_atomic(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    environment = MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))
    environment.reset(SessionContext(session_id))
    before = environment.state
    for number, choice in ((2, ChoiceId(0)), (1, ChoiceId(99))):
        with pytest.raises(InvalidActionError):
            environment.step(
                JointAction(
                    DecisionId(session_id, number), PlayerPair(choice, ChoiceId(1))
                )
            )
        assert environment.state is before


def test_score_overflow_does_not_commit(session_id: SessionId) -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue((ChoiceId(0), ChoiceId(1))),
        ((0.0, 1e308), (-1e308, 0.0)),
    )
    environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
    environment.reset(SessionContext(session_id))
    environment.step(
        JointAction(DecisionId(session_id, 1), PlayerPair(ChoiceId(0), ChoiceId(1)))
    )
    before = environment.state
    with pytest.raises(ValueError, match="finite"):
        environment.step(
            JointAction(DecisionId(session_id, 2), PlayerPair(ChoiceId(0), ChoiceId(1)))
        )
    assert environment.state is before
