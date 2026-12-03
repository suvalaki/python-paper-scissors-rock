"""Deterministic domain identities shared by engine tests."""

from uuid import UUID

import pytest

from game_engine.domain.identities import DecisionId, SessionId


@pytest.fixture
def session_id() -> SessionId:
    return SessionId(UUID(int=1))


@pytest.fixture
def decision_id(session_id: SessionId) -> DecisionId:
    return DecisionId(session_id, 1)
