"""Session identity and decision correlation invariants."""

from uuid import UUID

import pytest

from game_engine.domain.identities import DecisionId, SessionContext, SessionId


def test_decisions_are_distinct_between_rounds_and_sessions(
    session_id: SessionId,
) -> None:
    first = DecisionId(session_id, 1)
    assert first != DecisionId(session_id, 2)
    assert first != DecisionId(SessionId(UUID(int=2)), 1)
    assert first == DecisionId(SessionId(UUID(int=1)), 1)


@pytest.mark.parametrize("round_number", [0, -1, True, 1.5])
def test_invalid_round_numbers_are_rejected(
    session_id: SessionId, round_number: object
) -> None:
    with pytest.raises(ValueError, match="round_number"):
        DecisionId(session_id, round_number)  # ty: ignore[invalid-argument-type]


def test_session_identity_requires_a_uuid() -> None:
    with pytest.raises(TypeError, match="UUID"):
        SessionId("not-a-uuid")  # ty: ignore[invalid-argument-type]


@pytest.mark.parametrize("seed", [None, 0, 42])
def test_explicit_seed_context(session_id: SessionId, seed: int | None) -> None:
    assert SessionContext(session_id, seed).seed == seed


@pytest.mark.parametrize("seed", [-1, True, 1.5])
def test_invalid_seeds_are_rejected(session_id: SessionId, seed: object) -> None:
    with pytest.raises(ValueError, match="seed"):
        SessionContext(session_id, seed)  # ty: ignore[invalid-argument-type]
