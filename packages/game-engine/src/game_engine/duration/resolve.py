"""Normalize the supported legacy integer budget at the runtime boundary."""

from game_engine.duration.base import SessionDuration
from game_engine.duration.fixed import FixedRounds


def resolve_duration(rounds: int | SessionDuration) -> SessionDuration:
    return FixedRounds(rounds) if isinstance(rounds, int) else rounds
