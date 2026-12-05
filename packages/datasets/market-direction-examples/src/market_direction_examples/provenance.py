"""Source and feature fingerprints do not select experiment partitions."""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from hashlib import sha256

from market_direction_examples.base import MarketRecord


def source_fingerprint(records: Sequence[MarketRecord]) -> str:
    digest = sha256()
    for row in records:
        payload = [
            row.date.isoformat(),
            row.open,
            row.high,
            row.low,
            row.close,
            row.volume,
            [(a.available_at.isoformat(), a.title, a.url) for a in row.news],
        ]
        digest.update(
            json.dumps(payload, separators=(",", ":"), allow_nan=False).encode() + b"\n"
        )
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class MarketExamplesProvenance:
    ticker: str
    source_sha256: str
    schema_sha256: str
    examples_sha256: str
    window: int
    flat_threshold: str
