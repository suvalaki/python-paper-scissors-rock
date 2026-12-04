"""Domain-separated deterministic seeds require no mutable global RNG."""

from hashlib import sha256

from game_engine.domain.validation import require_count


def derived_seed(seed: int, segment: int, stream: str) -> int:
    require_count(seed, minimum=0, name="experiment seed")
    require_count(segment, minimum=0, name="segment index")
    digest = sha256(f"tabular-v1:{seed}:{segment}:{stream}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % (2**63)
