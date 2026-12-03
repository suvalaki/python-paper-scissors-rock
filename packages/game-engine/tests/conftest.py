"""Deterministic domain identities shared by engine tests."""

from uuid import UUID

import pytest

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.identities import DecisionId, SessionId
from game_engine.domain.specification import MatrixSpecification


@pytest.fixture
def session_id() -> SessionId:
    return SessionId(UUID(int=1))


@pytest.fixture
def decision_id(session_id: SessionId) -> DecisionId:
    return DecisionId(session_id, 1)


@pytest.fixture
def matrix_specification() -> MatrixSpecification[ChoiceId]:
    return MatrixSpecification(
        ChoiceCatalogue(tuple(ChoiceId(i) for i in range(3))),
        ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0)),
    )
