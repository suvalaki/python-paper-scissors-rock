"""Match labels identify the selected recipe, independently of a live policy."""

from hashlib import sha256

from game_cli.experience.models import PolicyIdentity
from game_cli.experience.words import counted
from game_cli.library.models import LibraryEntry
from game_engine.domain.identities import PlayerId
from game_engine.duration.base import SessionDuration
from game_engine.duration.fixed import FixedRounds
from rps_game_definition.game import Gesture


def policy_identity(entry: LibraryEntry[Gesture]) -> PolicyIdentity:
    return PolicyIdentity(entry.id, entry.label, entry.kind)


def duration_text(duration: SessionDuration) -> str:
    return (
        counted(duration.count, "round")
        if isinstance(duration, FixedRounds)
        else "Until exit"
    )


def seat_seed(seed: int | None, player: PlayerId) -> int | None:
    if seed is None:
        return None
    payload = f"rps-watch-v1:{seed}:{player.name}".encode()
    return int.from_bytes(sha256(payload).digest()[:8], "big") & (2**63 - 1)
